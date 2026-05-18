from app.query_process.agent.state import QueryGraphState
from app.core.logger import logger
import time
import httpx
import re
import json
from urllib.parse import quote
import os

def _native_baidu_search(query: str, max_results: int = 5):
    """
    高阶优化：原生态百度极速检索，免梯子，直通国内最新数据。
    使用标准浏览器伪装，通过解析 Baidu 的 JSON 埋点与 DOM 结构混合提取。
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Referer': 'https://www.baidu.com/',
            'Connection': 'keep-alive',
        }
        # 发起国内直连请求
        url = f"https://www.baidu.com/s?wd={quote(query)}"
        with httpx.Client(headers=headers, timeout=8.0, follow_redirects=True) as client:
            response = client.get(url)
            html = response.text
        
        results = []
        # 策略 1：提取 data-tools JSON 块，这是百度最稳定的结构化数据
        tools_matches = re.findall(r'data-tools=\'(\{.*?\})\'', html)
        for match in tools_matches:
            try:
                # 预清洗，处理双引号转义
                cleaned = match.replace('&quot;', '"')
                data = json.loads(cleaned)
                title = data.get("title", "").strip()
                raw_url = data.get("url", "").strip()
                if title and raw_url:
                    results.append({
                        "title": title,
                        "url": raw_url,
                        "snippet": f"来自百度的实时检索结果: {title}"
                    })
            except:
                continue

        # 策略 2：利用传统 H3 DOM 提取作为补充与去重
        h3_matches = re.findall(r'<h3[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, re.S)
        for link, raw_title in h3_matches:
            clean_title = re.sub(r'<[^>]+>', '', raw_title).strip()
            # 过滤掉已存在的
            if not clean_title or any(clean_title in r["title"] for r in results):
                continue
            if "百度" in clean_title and len(clean_title) < 6: # 过滤百度图片、贴吧等入口链接
                continue
            results.append({
                "title": clean_title,
                "url": link,
                "snippet": f"【网页标题】{clean_title}"
            })

        # 策略 3：寻找 c-abstract 文本块并补充给前面的条目
        abstracts = re.findall(r'class="[^"]*c-abstract[^"]*">(.*?)</div>', html, re.S)
        for i in range(min(len(results), len(abstracts))):
            snippet = re.sub(r'<[^>]+>', '', abstracts[i]).strip()
            if snippet:
                results[i]["snippet"] = snippet

        # 最终过滤无效数据并取前 N
        final_results = []
        seen_titles = set()
        for r in results:
            if not r["title"] or r["title"] in seen_titles:
                continue
            seen_titles.add(r["title"])
            final_results.append({
                "title": r["title"],
                "snippet": r["snippet"],
                "url": r["url"] if r["url"].startswith("http") else f"https://www.baidu.com{r['url']}",
                "source": "baidu"
            })
            if len(final_results) >= max_results:
                break
        
        return final_results

    except Exception as e:
        logger.error(f"百度本地检索异常: {str(e)}")
        return []

def node_web_search_online(state: QueryGraphState):
    """
    节点: Web Search (优先使用百度免代理国内直连，DuckDuckGo 作为兜底)
    """
    query = state.get("rewritten_query") or state.get("original_query", "")
    session_id = state.get("session_id", "unknown")
    
    scene = state.get("scene", "general")
    # 检查是否开启了联网搜索
    if not state.get("web_search_enabled"):
        logger.info(f"[{session_id}] [场景: {scene}] 联网搜索未开启，跳过")
        return {"web_search_docs": []}

    if not query:
        logger.warning(f"[{session_id}] [场景: {scene}] 搜索关键词为空，跳过")
        return {"web_search_docs": []}

    logger.info(f"[{session_id}] [场景: {scene}] 正在执行国内加速全网深度检索: {query}")
    
    # 1. 优先执行百度免代理检索（最适合学生环境，最快，数据最接地气）
    web_results = _native_baidu_search(query, max_results=5)
    
    if web_results:
        logger.info(f"[{session_id}] [场景: {scene}] 百度检索成功，召回 {len(web_results)} 条国内实时资料")
        
        # 🎯 [高阶增强]：深度爬取与页面解析模块 (使用原生库，确保容器环境零依赖报错)
        logger.info(f"[{session_id}] [场景: {scene}] 启动深度页面抓取，穿透网页抓取实体数据...")
        try:
            import html as html_lib
            fetch_headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9',
            }
            # 我们深度爬取前 5 条最有希望的网页
            targets = web_results[:5]
            with httpx.Client(headers=fetch_headers, timeout=6.0, follow_redirects=True, verify=False) as client:
                for i, r in enumerate(targets):
                    target_url = r.get('url')
                    if not target_url: continue
                    try:
                        logger.info(f"🚀 正在穿透第 {i+1} 个网页: {r.get('title')[:15]}...")
                        resp = client.get(target_url)
                        
                        # 🌟 [核心替换]：不依赖 bs4，使用标准正则+原生库进行完美的 HTML 清洗
                        raw_html = resp.text
                        # 1. 去除不可见的头部与脚本块
                        content = re.sub(r'<(head|script|style|noscript|iframe)[^>]*>.*?</\1>', ' ', raw_html, flags=re.S|re.I)
                        # 2. 暴力剥离所有 HTML 标签
                        content = re.sub(r'<[^>]+>', ' ', content)
                        # 3. 反转义 HTML 特殊字符 (如 &nbsp;, &quot; 等)
                        content = html_lib.unescape(content)
                        # 4. 压缩空白符
                        clean_text = ' '.join(content.split())
                        
                        if len(clean_text) > 200:
                            # 深度内容填充！把原本苍白的摘要替换为扎实的网页原汁原味内容！
                            logger.info(f"✅ 穿透成功，原生算法提取到 {len(clean_text)} 字深度文本信息！")
                            r['snippet'] = clean_text[:1000]
                        else:
                            logger.warning(f"⚠️ 抓取到的文本过短 ({len(clean_text)}字)，保留原始摘要。")
                    except Exception as inner_e:
                        logger.debug(f"网页抓取失败 {target_url}: {str(inner_e)}")
        except Exception as e:
            logger.error(f"深度抓取初始化失败: {str(e)}")

        # 🔍 [最终日志] 打印深度补充后的最终喂给 Rerank 的内容
        for idx, r in enumerate(web_results, 1):
             logger.info(f"🔍 [投喂到模型的结果 #{idx}] 标题: {r.get('title')} | 内容: {r.get('snippet')[:150]}...")
        
        return {"web_search_docs": web_results}
    
    logger.warning(f"[{session_id}] [场景: {scene}] 百度直连未召回结果，尝试切换到备用引擎...")
    
    # 确保 web_results 是一个空列表用于接下来存放结果
    web_results = []

    # 2. 备用兜底：原有的 DDGS 引擎
    try:
        from ddgs import DDGS
        proxy = os.getenv("WEB_SEARCH_PROXY")
        with DDGS(proxy=proxy) as ddgs:
            # 修复：底层 ddgs 库已停用 backend="bing"，此处改用默认自动模式
            results = ddgs.text(query, max_results=5)
            for res in results:
                if not res: continue
                web_results.append({
                    "title": res.get("title", ""),
                    "snippet": res.get("body", ""),
                    "url": res.get("href", ""),
                    "source": "duckduckgo"
                })
        logger.info(f"[{session_id}] [场景: {scene}] 联网搜索备用引擎完成，获取 {len(web_results)} 条参考资料")
        # 🔍 [新增日志] 打印备用引擎检索到的内容
        for idx, r in enumerate(web_results, 1):
             logger.info(f"🔍 [备用搜索 #{idx}] 标题: {r.get('title')} | 摘要: {r.get('snippet')[:100]}...")
    except Exception as e:
        logger.error(f"[{session_id}] [场景: {scene}] 所有联网搜索引擎均不可用: {str(e)}")
        web_results = []

    return {"web_search_docs": web_results}
