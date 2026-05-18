<template>
  <div class="ecommerce-container">
    <!-- 顶部状态栏 -->
    <div class="top-bar">
      <div class="container">
        <div class="left">
          <span>中国大陆</span>
          <span class="location">北京 <i class="chevron"></i></span>
        </div>
        <div class="right">
          <a href="#" class="highlight">亲，请登录</a>
          <a href="#">免费注册</a>
          <span class="sep">|</span>
          <a href="#" @click="backToMain">我的灵犀助手</a>
          <a href="#">我的淘宝</a>
          <a href="#">购物车 <span class="count">1</span></a>
          <a href="#">收藏夹</a>
          <a href="#">商家中心</a>
          <a href="#">客户服务</a>
        </div>
      </div>
    </div>

    <!-- 搜索栏 -->
    <div class="search-section">
      <div class="container">
        <div class="logo" @click="backToMain">
          <div class="logo-text">灵犀<span>商城</span></div>
          <div class="logo-sub">LINGXI SHOP</div>
        </div>
        <div class="search-wrapper">
          <div class="search-tabs">
            <span class="active">宝贝</span>
            <span>天猫</span>
            <span>店铺</span>
          </div>
          <div class="search-input-group">
            <input type="text" v-model="searchInput" placeholder="搜索全球好物..." />
            <button class="search-btn">搜索</button>
          </div>
          <div class="hot-keywords">
            <a href="#">新款羽绒服</a>
            <a href="#">小米14</a>
            <a href="#">保暖内衣</a>
            <a href="#">零食大礼包</a>
          </div>
        </div>
        <div class="qr-code">
          <div class="qr-box"></div>
          <span>手机逛灵犀</span>
        </div>
      </div>
    </div>

    <!-- 主导航 -->
    <div class="main-nav">
      <div class="container">
        <div class="category-header">主题市场</div>
        <nav>
          <a href="#" class="active">首页</a>
          <a href="#">天猫</a>
          <a href="#">聚划算</a>
          <a href="#">天猫超市</a>
          <span class="sep">|</span>
          <a href="#">飞猪旅行</a>
          <a href="#">阿里拍卖</a>
          <a href="#">淘宝数码</a>
          <a href="#">智能家居</a>
        </nav>
      </div>
    </div>

    <!-- 核心展示区 -->
    <div class="hero-section container">
      <!-- 侧边分类 -->
      <aside class="category-sidebar">
        <div class="cat-item" v-for="cat in categories" :key="cat.name">
          <span class="cat-name">{{ cat.name }}</span>
          <div class="cat-sub">
            <span v-for="sub in cat.subs" :key="sub">{{ sub }}</span>
          </div>
          <i class="arrow"></i>
        </div>
      </aside>

      <!-- 轮播图 -->
      <main class="main-gallery">
        <div class="banner-box">
          <div class="banner-overlay">
            <h2>双11·灵犀好物节</h2>
            <p>全场每满300减50，上不封顶</p>
            <button class="buy-now">立即抢购</button>
          </div>
        </div>
        <div class="sub-banners">
          <div class="sub-item" style="background: linear-gradient(135deg, #FF9A9E 0%, #FAD0C4 100%);">
            <span>新品首发</span>
          </div>
          <div class="sub-item" style="background: linear-gradient(135deg, #A18CD1 0%, #FBC2EB 100%);">
            <span>大牌内购</span>
          </div>
        </div>
      </main>

      <!-- 用户面板 -->
      <aside class="user-panel">
        <div class="user-info">
          <div class="avatar"></div>
          <p>Hi! {{ userStore.username || '游客' }}</p>
          <div class="actions">
            <button>领券</button>
            <button>会员</button>
          </div>
        </div>
        <div class="news">
          <div class="news-header">
            <span class="active">公告</span>
            <span>规则</span>
            <span>论坛</span>
          </div>
          <ul>
            <li><span>[公告]</span> 灵犀智守上线啦</li>
            <li><span>[安全]</span> 电商防骗手册</li>
            <li><span>[活动]</span> 校园合伙人招募</li>
          </ul>
        </div>
        <div class="quick-services">
          <div class="service-item" v-for="s in services" :key="s.name">
            <i :class="s.icon"></i>
            <span>{{ s.name }}</span>
          </div>
        </div>
      </aside>
    </div>

    <!-- 猜你喜欢 -->
    <div class="guess-like container">
      <div class="section-title">
        <div class="line"></div>
        <div class="text">
          <i class="heart-icon"></i>
          猜你喜欢
        </div>
        <div class="line"></div>
      </div>
      <div class="product-grid">
        <div class="product-card" v-for="p in products" :key="p.id">
          <div class="p-img">
             <img :src="p.image" :alt="p.name" />
          </div>
          <div class="p-info">
            <div class="p-name">{{ p.name }}</div>
            <div class="p-tags">
              <span class="tag-red" v-if="p.isHot">热销</span>
              <span class="tag-blue">极速达</span>
            </div>
            <div class="p-price">
              <span class="currency">¥</span>
              <span class="val">{{ p.price }}</span>
              <span class="sales">{{ p.sales }}人付款</span>
            </div>
          </div>
          <div class="card-hover">
            <button @click="addToCart(p)">加入购物车</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 悬浮客服按钮 -->
    <div class="float-service" @click="toggleChatPopup" :class="{ 'active': showChatPopup }">
      <div class="service-icon">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
          <path d="M21 11.5C21.0034 12.8199 20.6951 14.1219 20.1 15.3C19.3944 16.7118 18.3098 17.8992 16.9674 18.7293C15.6251 19.5594 14.0782 19.9994 12.5 20C11.1801 20.0035 9.87812 19.6951 8.7 19.1L3 21L4.9 15.3C4.30493 14.1219 3.99656 12.8199 4 11.5C4.00061 9.92179 4.44061 8.37488 5.27072 7.03258C6.10083 5.69028 7.28825 4.6056 8.7 3.90003C9.87812 3.30496 11.1801 2.99659 12.5 3.00003H13C15.0843 3.11502 17.053 3.99479 18.5291 5.47089C20.0052 6.94699 20.885 8.91568 21 11V11.5Z" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
      </div>
      <span v-if="!showChatPopup">联系客服</span>
    </div>

    <!-- 聊天弹窗 -->
    <div class="chat-popup" v-if="showChatPopup">
      <div class="chat-header">
        <div class="shop-info">
          <div class="shop-avatar"></div>
          <div class="shop-detail">
            <span class="name">灵犀自营旗舰店</span>
            <span class="status">在线</span>
          </div>
        </div>
        <button class="close-btn" @click="showChatPopup = false">×</button>
      </div>
      <div class="chat-messages" ref="messagesContainer">
        <div v-for="(msg, i) in messages" :key="i" :class="['msg', msg.role]">
          <div class="msg-avatar"></div>
          <div class="msg-bubble">
            <div v-if="msg.isLoading" class="loading-dots">
              <span></span><span></span><span></span>
            </div>
            <div v-else-if="msg.imageUrl" class="msg-image">
              <img :src="msg.imageUrl" />
            </div>
            <div v-else v-html="renderMessage(msg.content)"></div>
          </div>
        </div>
      </div>
      <div class="chat-input-area">
        <div class="toolbar">
          <i class="t-icon">😊</i>
          <i class="t-icon" @click="$refs.fileInput.click()">🖼️</i>
          <i class="t-icon">📁</i>
          <input type="file" ref="fileInput" @change="handleImageUpload" style="display:none" />
        </div>
        <div class="input-box">
          <textarea v-model="userInput" @keyup.enter="sendMessage" placeholder="描述您遇到的问题..."></textarea>
          <button class="send-btn" @click="sendMessage">发送</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import { ApiService } from '../services/api'
import MarkdownIt from 'markdown-it'
const md = new MarkdownIt({ breaks: true, linkify: true })
const messagesContainer = ref<HTMLElement | null>(null)

const router = useRouter()
const userStore = useUserStore()

const searchInput = ref('')
const userInput = ref('')
const showChatPopup = ref(false)
const conversationId = ref<number | null>(null)
const pendingImages = ref<string[]>([]) // 【新增】：保存待发送图片的 Base64 列表

const categories = [
  { name: '女装 / 内衣 / 奢品', subs: ['连衣裙', '精品内衣', '轻奢女装'] },
  { name: '女鞋 / 箱包 / 钟表', subs: ['高跟鞋', '手提包', '大牌腕表'] },
  { name: '男装 / 户外 / 运动', subs: ['夹克', '冲锋衣', '篮球鞋'] },
  { name: '美妆 / 个护 / 清洁', subs: ['精华液', '电动牙刷', '进口洗护'] },
  { name: '电脑 / 办公 / 数码', subs: ['笔记本', '显卡', '单反相机'] },
  { name: '手机 / 运营商 / 影音', subs: ['iPhone', '5G套餐', '投影仪'] },
]

const services = [
  { name: '话费', icon: 'i-phone' },
  { name: '旅行', icon: 'i-trip' },
  { name: '车险', icon: 'i-car' },
  { name: '游戏', icon: 'i-game' },
]

const products = ref([
  { id: 1, name: '灵犀智能手表 Pro - 旗舰级血氧监测', price: '1299', sales: '1.2万', isHot: true, image: 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=300&h=300&fit=crop' },
  { id: 2, name: '极简白 降噪蓝牙耳机 - 30小时长续航', price: '499', sales: '8000', isHot: false, image: 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=300&h=300&fit=crop' },
  { id: 3, name: '全铝合金 机械键盘 RGB背光 红轴', price: '368', sales: '3500', isHot: true, image: 'https://images.unsplash.com/photo-1511467687858-23d96c32e4ae?w=300&h=300&fit=crop' },
  { id: 4, name: '人体工学办公椅 - 护腰透气款', price: '899', sales: '2.1万', isHot: true, image: 'https://images.unsplash.com/photo-1580480055273-228ff5388ef8?w=300&h=300&fit=crop' },
  { id: 5, name: '4K 超清 激光投影仪 家庭影院', price: '3299', sales: '500', isHot: false, image: 'https://images.unsplash.com/photo-1535016120720-40c646bebbbb?w=300&h=300&fit=crop' },
  { id: 6, name: '便携式 胶囊咖啡机 奶油白', price: '549', sales: '4600', isHot: false, image: 'https://images.unsplash.com/photo-1559056199-641a0ac8b55e?w=300&h=300&fit=crop' },
])

const messages = ref([
  { role: 'assistant', content: '您好！欢迎光临灵犀旗舰店，我是店长助理，请问有什么可以帮您的？' }
])

const backToMain = () => router.push('/')
const toggleChatPopup = async () => {
  showChatPopup.value = !showChatPopup.value
  if (showChatPopup.value) {
    if (!conversationId.value) {
      conversationId.value = await ApiService.createConversation()
    }
    nextTick(scrollToBottom)
  }
}

const renderMessage = (content: string) => {
  if (!content) return ''
  return md.render(String(content))
}
const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

const sendMessage = async () => {
  // 只要有文字 或 有图片，就允许发送
  const hasText = userInput.value.trim().length > 0
  const hasImages = pendingImages.value.length > 0
  
  if (!hasText && !hasImages) return

  const query = userInput.value
  const imagesToSend = [...pendingImages.value] // 复制当前待发图片快照
  
  // 将用户输入上屏
  if (hasText) {
    messages.value.push({ role: 'user', content: query })
  }
  
  userInput.value = ''
  pendingImages.value = [] // 清空待发队列
  nextTick(scrollToBottom)

  messages.value.push({ role: 'assistant', content: '', isLoading: true })
  
  try {
    if (!conversationId.value) {
        conversationId.value = await ApiService.createConversation()
    }

    // 【核心修正】：向下游传递收集好的 Base64 图片数据
    const reader = await ApiService.chat(
        [{ content: query }], 
        conversationId.value, 
        undefined, 
        'ecommerce',
        imagesToSend
    )

    const loadingIdx = messages.value.findIndex(m => m.isLoading)
    if (loadingIdx > -1) messages.value.splice(loadingIdx, 1)

    if (!reader) throw new Error('No reader available')

    messages.value.push({ role: 'assistant', content: '' })
    
    await ApiService.handleChatStream(reader, (chunk) => {
      const last = messages.value[messages.value.length - 1]
      if (last) {
        last.content = chunk.content
        nextTick(scrollToBottom)
      }
    })
  } catch (err) {
    console.error(err)
    const loadingIdx = messages.value.findIndex(m => m.isLoading)
    if (loadingIdx > -1) messages.value.splice(loadingIdx, 1)
    messages.value.push({ role: 'assistant', content: '抱歉，服务繁忙，请稍后再试。' })
  }
}

const handleChatStream = async (reader: ReadableStreamDefaultReader<Uint8Array>) => {
  const decoder = new TextDecoder()
  let currentContent = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    const chunk = decoder.decode(value)
    const lines = chunk.split('\n')
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const content = line.slice(6).trim()
        if (content === '[DONE]') continue
        const clean = content.replace(/^"|"$/g, '').replace(/\\n/g, '\n')
        currentContent += clean
        const last = messages.value[messages.value.length - 1]
        if (last) last.content = currentContent
        nextTick(scrollToBottom)
      }
    }
  }
}

const handleImageUpload = async (e: Event) => {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  
  // 1. 本地快速预览展示
  const previewUrl = URL.createObjectURL(file)
  messages.value.push({ role: 'user', content: '', imageUrl: previewUrl })
  nextTick(scrollToBottom)

  // 2. 真正的核心逻辑：读取为 Base64 并推入待发缓存区，随下一条对话包发往后端
  const reader = new FileReader()
  reader.onload = (event) => {
    const base64Str = event.target?.result as string
    if (base64Str) {
       pendingImages.value.push(base64Str)
       // 只要用户选了图，就自动尝试立刻激活发送链路（类似微信体验）
       // 如果您希望用户必须再点一下发送，可以把下面这行注释掉
       sendMessage()
    }
  }
  reader.readAsDataURL(file)
  
  // 清空 input 以允许重复上传同一张图
  ;(e.target as HTMLInputElement).value = ''
}
</script>

<style scoped>
.ecommerce-container {
  background: #f4f4f4;
  min-height: 100vh;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}

.container {
  width: 1190px;
  margin: 0 auto;
}

/* Top Bar */
.top-bar {
  background: #f5f5f5;
  height: 32px;
  line-height: 32px;
  font-size: 12px;
  color: #6c6c6c;
  border-bottom: 1px solid #eee;
}

.top-bar .container {
  display: flex;
  justify-content: space-between;
}

.top-bar a {
  color: #6c6c6c;
  margin: 0 10px;
  text-decoration: none;
}

.top-bar a:hover { color: #f40; }
.top-bar .highlight { color: #f40; }
.top-bar .sep { color: #ccc; }

/* Search Section */
.search-section {
  background: #fff;
  padding: 25px 0;
}

.search-section .container {
  display: flex;
  align-items: center;
}

.logo {
  width: 190px;
  cursor: pointer;
}

.logo-text {
  font-size: 32px;
  font-weight: bold;
  color: #f40;
}

.logo-text span { color: #333; }
.logo-sub { font-size: 10px; color: #999; letter-spacing: 2px; margin-top: -5px; }

.search-wrapper {
  flex: 1;
  margin: 0 60px;
}

.search-tabs {
  margin-bottom: 5px;
  padding-left: 15px;
}

.search-tabs span {
  font-size: 12px;
  margin-right: 15px;
  cursor: pointer;
}

.search-tabs span.active {
  color: #fff;
  background: #f40;
  padding: 2px 8px;
  border-radius: 4px 4px 0 0;
}

.search-input-group {
  display: flex;
  border: 2px solid #f40;
  border-radius: 20px;
  overflow: hidden;
  height: 40px;
}

.search-input-group input {
  flex: 1;
  border: none;
  padding: 0 20px;
  outline: none;
  font-size: 14px;
}

.search-input-group .search-btn {
  width: 90px;
  background: #f40;
  color: #fff;
  border: none;
  font-size: 16px;
  font-weight: bold;
  cursor: pointer;
}

.hot-keywords {
  margin-top: 5px;
  padding-left: 15px;
}

.hot-keywords a {
  font-size: 12px;
  color: #999;
  margin-right: 12px;
  text-decoration: none;
}

.qr-code {
  width: 100px;
  text-align: center;
  font-size: 12px;
  color: #999;
}

.qr-box {
  width: 80px;
  height: 80px;
  background: #eee;
  margin: 0 auto 5px;
  border: 1px solid #eee;
}

/* Main Nav */
.main-nav {
  background: linear-gradient(to right, #ff9000 0, #ff5000 100%);
  height: 36px;
  line-height: 36px;
  color: #fff;
}

.main-nav .container {
  display: flex;
}

.category-header {
  width: 190px;
  background: #f40;
  text-align: center;
  font-weight: bold;
}

.main-nav nav {
  padding-left: 20px;
}

.main-nav nav a {
  color: #fff;
  text-decoration: none;
  margin-right: 25px;
  font-weight: bold;
}

.main-nav .sep { margin-right: 25px; opacity: 0.5; }

/* Hero Section */
.hero-section {
  display: flex;
  margin-top: 10px;
  gap: 10px;
  height: 520px;
}

.category-sidebar {
  width: 190px;
  background: #fff;
  border: 1px solid #f40;
  display: flex;
  flex-direction: column;
}

.cat-item {
  flex: 1;
  padding: 0 15px;
  display: flex;
  align-items: center;
  font-size: 14px;
  cursor: pointer;
  position: relative;
}

.cat-item:hover {
  background: #ffe8e8;
  color: #f40;
}

.cat-item .cat-name { font-weight: bold; margin-right: 10px; }
.cat-item .cat-sub {
  font-size: 12px;
  color: #999;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.cat-item .cat-sub span::after { content: '/'; margin: 0 2px; }

/* Main Gallery */
.main-gallery {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.banner-box {
  flex: 2;
  background: url('https://images.unsplash.com/photo-1607082348824-0a96f2a4b9da?w=800&h=400&fit=crop') center/cover;
  border-radius: 8px;
  position: relative;
  overflow: hidden;
}

.banner-overlay {
  position: absolute;
  left: 50px;
  top: 50%;
  transform: translateY(-50%);
  color: #fff;
  text-shadow: 0 2px 4px rgba(0,0,0,0.3);
}

.banner-overlay h2 { font-size: 42px; margin: 0; }
.banner-overlay p { font-size: 18px; margin: 10px 0 25px; }
.buy-now {
  background: #f40;
  color: #fff;
  border: none;
  padding: 12px 30px;
  font-size: 18px;
  font-weight: bold;
  border-radius: 25px;
  cursor: pointer;
}

.sub-banners {
  flex: 1;
  display: flex;
  gap: 10px;
}

.sub-item {
  flex: 1;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: bold;
  color: #fff;
  cursor: pointer;
}

/* User Panel */
.user-panel {
  width: 290px;
  background: #fff;
  display: flex;
  flex-direction: column;
  padding: 20px;
  border-radius: 8px;
}

.user-info {
  text-align: center;
}

.user-info .avatar {
  width: 60px;
  height: 60px;
  background: #eee;
  border-radius: 50%;
  margin: 0 auto 10px;
}

.user-info .actions {
  display: flex;
  gap: 10px;
  margin-top: 15px;
}

.user-info .actions button {
  flex: 1;
  height: 25px;
  border-radius: 12px;
  border: 1px solid #f40;
  background: #fff;
  color: #f40;
  font-size: 12px;
  cursor: pointer;
}

.news {
  margin-top: 25px;
}

.news-header {
  border-bottom: 1px solid #eee;
  padding-bottom: 5px;
  margin-bottom: 10px;
}

.news-header span {
  font-size: 12px;
  margin-right: 15px;
  cursor: pointer;
}

.news-header span.active { font-weight: bold; color: #f40; }

.news ul { list-style: none; padding: 0; }
.news li { font-size: 12px; color: #666; margin-bottom: 8px; }
.news li span { color: #f40; margin-right: 5px; }

.quick-services {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  margin-top: auto;
  border-top: 1px solid #eee;
  padding-top: 15px;
}

.service-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  font-size: 12px;
  color: #666;
  cursor: pointer;
}

/* Guess Like */
.guess-like {
  margin-top: 40px;
  padding-bottom: 60px;
}

.section-title {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 20px;
  margin-bottom: 30px;
}

.section-title .text {
  font-size: 24px;
  font-weight: bold;
  color: #f40;
}

.section-title .line {
  height: 1px;
  background: #ddd;
  flex: 1;
}

.product-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 15px;
}

.product-card {
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  transition: all 0.3s;
  cursor: pointer;
  position: relative;
}

.product-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 20px rgba(0,0,0,0.1);
}

.product-card .p-img {
  height: 220px;
  background: #f9f9f9;
}

.product-card .p-img img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.product-card .p-info {
  padding: 12px;
}

.product-card .p-name {
  font-size: 14px;
  height: 40px;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  margin-bottom: 8px;
}

.product-card .p-tags {
  margin-bottom: 10px;
}

.product-card .p-tags span {
  font-size: 10px;
  padding: 1px 4px;
  border-radius: 2px;
  margin-right: 5px;
}

.tag-red { border: 1px solid #f40; color: #f40; }
.tag-blue { border: 1px solid #00a0e9; color: #00a0e9; }

.product-card .p-price {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
}

.product-card .currency { color: #f40; font-size: 12px; }
.product-card .val { color: #f40; font-size: 20px; font-weight: bold; }
.product-card .sales { color: #999; font-size: 12px; }

.card-hover {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  background: #f40;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  transform: translateY(100%);
  transition: 0.3s;
}

.product-card:hover .card-hover { transform: translateY(0); }
.card-hover button { background: none; border: none; color: #fff; font-weight: bold; cursor: pointer; }

/* Float Service */
.float-service {
  position: fixed;
  right: 20px;
  bottom: 100px;
  width: 60px;
  height: 60px;
  background: #f40;
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 10px;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(255, 68, 0, 0.4);
  transition: 0.3s;
  z-index: 100;
}

.float-service:hover { transform: scale(1.1); }
.float-service.active { border-radius: 10px; width: 40px; height: 40px; }

/* Chat Popup */
.chat-popup {
  position: fixed;
  right: 20px;
  bottom: 110px;
  width: 380px;
  height: 550px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 10px 30px rgba(0,0,0,0.15);
  display: flex;
  flex-direction: column;
  z-index: 101;
  overflow: hidden;
}

.chat-header {
  background: #f40;
  padding: 15px;
  color: #fff;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.shop-info { display: flex; align-items: center; gap: 10px; }
.shop-avatar { width: 36px; height: 36px; background: #fff; border-radius: 50%; }
.shop-detail { display: flex; flex-direction: column; }
.shop-detail .name { font-weight: bold; font-size: 14px; }
.shop-detail .status { font-size: 10px; opacity: 0.8; }
.chat-header .close-btn { background: none; border: none; color: #fff; font-size: 24px; cursor: pointer; }

.chat-messages {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
  background: #f9f9f9;
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.msg { display: flex; gap: 10px; max-width: 85%; }
.msg.user { align-self: flex-end; flex-direction: row-reverse; }
.msg-avatar { width: 32px; height: 32px; background: #ddd; border-radius: 50%; flex-shrink: 0; }
.msg.assistant .msg-avatar { background: #f40; }
.msg-bubble {
  background: #fff;
  padding: 10px 15px;
  border-radius: 4px 12px 12px 12px;
  font-size: 14px;
  line-height: 1.5;
  box-shadow: 0 2px 4px rgba(0,0,0,0.05);
}
.msg.user .msg-bubble {
  background: #f40;
  color: #fff;
  border-radius: 12px 4px 12px 12px;
}

.chat-input-area {
  padding: 10px 15px 15px;
  border-top: 1px solid #eee;
}

.toolbar { display: flex; gap: 15px; margin-bottom: 10px; color: #666; font-size: 18px; }
.t-icon { cursor: pointer; }

.input-box { display: flex; gap: 10px; }
.input-box textarea {
  flex: 1;
  height: 60px;
  border: 1px solid #ddd;
  border-radius: 4px;
  padding: 8px;
  resize: none;
  outline: none;
  font-size: 13px;
}

.send-btn {
  width: 60px;
  background: #f40;
  color: #fff;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-weight: bold;
}

.loading-dots span {
  display: inline-block;
  width: 6px;
  height: 6px;
  background: #ccc;
  border-radius: 50%;
  margin-right: 4px;
  animation: dot 1.4s infinite linear;
}

@keyframes dot {
  0% { opacity: 0.2; transform: scale(0.8); }
  50% { opacity: 1; transform: scale(1); }
  100% { opacity: 0.2; transform: scale(0.8); }
}
</style>