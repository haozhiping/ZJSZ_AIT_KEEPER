"""
【启动入口】业务级 RAG & Agent 综合全场景评测入口。
执行此脚本，将自动遍历所有预设场景，进行端到端的流转断言与性能快照统计。
"""
import os
import sys
from dotenv import load_dotenv

# 强制锚定当前脚本所在的项目路径上下文
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
sys.path.insert(0, PROJECT_ROOT)

# 加载必要的本地环境变量（数据库连接、LLM API Key等）
load_dotenv(dotenv_path=os.path.join(PROJECT_ROOT, ".env"))

import asyncio
from evaluate.evaluator import CombinedEvaluator

def main():
    print("""
╔════════════════════════════════════════════════════════╗
║   🤖 灵犀智守(AIT_KEEPER) 混合全场景评测套件启动中...   ║
║   ▶ 维度A: RAG - 召回率/答案匹配/Context透视          ║
║   ▶ 维度B: Agent - 决策树/必经节点/轨迹合规性          ║
╚════════════════════════════════════════════════════════╝
    """)
    
    try:
        runner = CombinedEvaluator()
        # 【核心修复】：异步启动异步流
        asyncio.run(runner.run_all())
        print("\n🎉 [所有评测执行完毕] 报告摘要已在控制台打印。")
        
    except KeyboardInterrupt:
        print("\n⚠️ 用户中断了评测进程。")
    except Exception as e:
        print(f"\n❌ 系统级启动失败，请检查环境依赖和数据库连接状况: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
