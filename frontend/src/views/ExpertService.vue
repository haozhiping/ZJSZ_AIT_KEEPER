<template>
  <div class="expert-workspace" :class="currentSceneId">
    <!-- 左侧专家名片栏 -->
    <aside class="expert-sidebar">
      <div class="back-home" @click="goHome">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M19 12H5M12 19l-7-7 7-7"/>
        </svg>
      </div>
      
      <div class="expert-profile">
        <div class="expert-avatar">{{ expertInfo?.icon || '🤖' }}</div>
        <h2 class="expert-name">{{ expertInfo?.name || '加载中...' }}</h2>
        <p class="expert-desc">{{ expertInfo?.description }}</p>
      </div>

      <div class="workspace-tools">
        <div class="tool-group">
          <label>高级能力</label>
          <div class="tool-item" :class="{ active: isDeepThinking }" @click="toggleDeepThinking">
            <span class="t-icon">🧠</span>
            <div class="t-info">
              <span class="t-name">深度思考</span>
              <span class="t-status">{{ isDeepThinking ? '已开启' : '未开启' }}</span>
            </div>
            <div class="t-toggle"></div>
          </div>
          
          <div class="tool-item" :class="{ active: isSearching }" @click="toggleSearch">
            <span class="t-icon">🌐</span>
            <div class="t-info">
              <span class="t-name">联网搜索</span>
              <span class="t-status">{{ isSearching ? '已开启' : '未开启' }}</span>
            </div>
            <div class="t-toggle"></div>
          </div>
        </div>

        <div class="tool-group">
          <label>知识库隔离状态</label>
          <div class="kb-status">
            <span class="dot"></span>
            已关联 {{ expertInfo?.name }} 专项知识
          </div>
        </div>
      </div>
    </aside>

    <!-- 右侧主对话区 -->
    <main class="chat-main">
      <div class="chat-header">
        <div class="session-info">
          <span class="id-badge">ID: {{ conversationId || 'NEW' }}</span>
          <span class="mode-tag">{{ isDeepThinking ? 'DeepThink' : (isSearching ? 'Search' : 'Chat') }}</span>
        </div>
      </div>

      <div class="chat-messages" ref="messagesContainer">
        <div v-for="(msg, i) in messages" :key="i" :class="['msg-row', msg.role]">
          <div class="msg-avatar">{{ msg.role === 'user' ? '👤' : expertInfo?.icon }}</div>
          <div class="msg-content">
            <div class="bubble" v-html="renderMessage(msg)"></div>
          </div>
        </div>
        <div v-if="isLoading" class="typing-indicator">
          <div class="dot-typing">
            <span></span><span></span><span></span>
          </div>
          {{ agentStatus || '专家正在思考中...' }}
        </div>
      </div>

      <div class="chat-footer">
        <div class="input-container">
          <div class="input-toolbar">
            <button class="t-btn" @click="$refs.fileInput.click()">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
            </button>
            <input type="file" ref="fileInput" @change="handleFileUpload" style="display:none" />
            <div v-if="uploadedFile" class="file-tag">
              📄 {{ uploadedFile.name }} <span class="remove" @click="uploadedFile = null">×</span>
            </div>
          </div>
          <textarea 
            v-model="userInput" 
            @keydown.enter.prevent="sendMessage" 
            :placeholder="'向' + (expertInfo?.name || '专家') + '提问...'"
          ></textarea>
          <button class="send-btn" @click="sendMessage" :disabled="!userInput.trim() || isLoading">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"/></svg>
          </button>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ApiService } from '../services/api'
import MarkdownIt from 'markdown-it'

const route = useRoute()
const router = useRouter()
const md = new MarkdownIt({ breaks: true, linkify: true })

const currentSceneId = computed(() => route.params.id as string)
const expertInfo = ref<any>(null)
const messages = ref<any[]>([])
const userInput = ref('')
const conversationId = ref<number | null>(null)
const isLoading = ref(false)
const agentStatus = ref('')
const isDeepThinking = ref(false)
const isSearching = ref(false)
const uploadedFile = ref<File | null>(null)
const taskId = ref<string | null>(null)
const messagesContainer = ref<HTMLElement | null>(null)

const goHome = () => router.push('/')
const toggleDeepThinking = () => { isDeepThinking.value = !isDeepThinking.value; if(isDeepThinking.value) isSearching.value = false }
const toggleSearch = () => { isSearching.value = !isSearching.value; if(isSearching.value) isDeepThinking.value = false }

const renderMessage = (msg: any) => {
  return md.render(msg.content)
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const handleFileUpload = async (e: Event) => {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  uploadedFile.value = file
  // 执行上传逻辑获取 taskId...
  const formData = new FormData()
  formData.append('file', file)
  const res = await fetch('http://localhost:8000/api/v1/import/upload', {
    method: 'POST',
    body: formData
  })
  const data = await res.json()
  taskId.value = data.task_id
}

const sendMessage = async () => {
  if (!userInput.value.trim() || isLoading.value) return
  
  const query = userInput.value
  messages.value.push({ role: 'user', content: query })
  userInput.value = ''
  isLoading.value = true
  scrollToBottom()

  try {
    if (!conversationId.value) {
      conversationId.value = await ApiService.createConversation()
    }

    let reader: ReadableStreamDefaultReader<Uint8Array> | null = null
    if (isSearching.value) {
      reader = await ApiService.search([{content: query}], conversationId.value, taskId.value || undefined, currentSceneId.value)
    } else if (isDeepThinking.value) {
      reader = await ApiService.reason([{content: query}], conversationId.value, taskId.value || undefined, currentSceneId.value)
    } else {
      reader = await ApiService.chat([{content: query}], conversationId.value, taskId.value || undefined, currentSceneId.value)
    }

    if (!reader) throw new Error('Reader failed')

    messages.value.push({ role: 'assistant', content: '' })
    agentStatus.value = '正在连接服务...'
    await ApiService.handleChatStream(reader, (chunk) => {
      if (chunk.type === 'status') {
        agentStatus.value = chunk.msg
      } else {
        const last = messages.value[messages.value.length - 1]
        if (last) {
          last.content = chunk.content
          scrollToBottom()
        }
      }
    })
    agentStatus.value = ''
  } catch (err) {
    console.error(err)
    messages.value.push({ role: 'assistant', content: '抱歉，服务请求失败。' })
  } finally {
    isLoading.value = false
  }
}

watch([isLoading, agentStatus], () => {
  nextTick(() => {
    scrollToBottom()
  })
})

onMounted(async () => {
  const scenes = await ApiService.getScenes()
  expertInfo.value = scenes.find((s: any) => s.id === currentSceneId.value)
  
  messages.value.push({
    role: 'assistant',
    content: `你好！我是${expertInfo.value?.name}。已为你加载专用知识库。你可以通过左侧面板切换深度思考或联网搜索模式。请问有什么可以帮您的？`
  })
})
</script>

<style scoped>
.expert-workspace {
  display: flex;
  height: 100vh;
  background: #f8fafc;
  color: #1e293b;
  font-family: 'Inter', system-ui, sans-serif;
}

/* 侧边栏 */
.expert-sidebar {
  width: 300px;
  background: #ffffff;
  border-right: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  padding: 24px;
}

.back-home {
  cursor: pointer;
  color: #64748b;
  margin-bottom: 32px;
  transition: 0.2s;
}
.back-home:hover { color: #2563eb; }

.expert-avatar {
  font-size: 48px;
  background: #f1f5f9;
  width: 80px; height: 80px;
  border-radius: 20px;
  display: flex; align-items: center; justify-content: center;
  margin-bottom: 20px;
}

.expert-name { font-size: 24px; font-weight: 800; margin: 0 0 8px; color: #0f172a; }
.expert-desc { font-size: 14px; color: #64748b; line-height: 1.6; margin-bottom: 40px; }

.tool-group label {
  display: block;
  font-size: 12px;
  text-transform: uppercase;
  font-weight: 700;
  color: #94a3b8;
  margin-bottom: 16px;
  letter-spacing: 1px;
}

.tool-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  margin-bottom: 12px;
  cursor: pointer;
  transition: 0.3s;
}
.tool-item.active {
  background: #eff6ff;
  border-color: #3b82f6;
}

.t-icon { font-size: 20px; }
.t-info { flex: 1; display: flex; flex-direction: column; }
.t-name { font-size: 14px; font-weight: 700; color: #1e293b; }
.t-status { font-size: 11px; color: #64748b; }

.t-toggle {
  width: 12px; height: 12px;
  border-radius: 50%;
  background: #cbd5e1;
}
.active .t-toggle { background: #3b82f6; box-shadow: 0 0 8px rgba(59,130,246,0.5); }

.kb-status {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #059669;
  font-weight: 600;
  background: #ecfdf5;
  padding: 8px 12px;
  border-radius: 8px;
}
.dot { width: 6px; height: 6px; background: #10b981; border-radius: 50%; }

/* 主对话区 */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #ffffff;
}

.chat-header {
  height: 64px;
  border-bottom: 1px solid #f1f5f9;
  display: flex;
  align-items: center;
  padding: 0 24px;
}

.id-badge { font-family: monospace; font-size: 12px; color: #94a3b8; background: #f8fafc; padding: 2px 8px; border-radius: 4px; }
.mode-tag { margin-left: 12px; font-size: 12px; font-weight: 700; color: #3b82f6; }

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 40px 10%;
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.msg-row { display: flex; gap: 20px; }
.msg-avatar { width: 36px; height: 36px; border-radius: 10px; background: #f1f5f9; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }

.bubble {
  max-width: 800px;
  line-height: 1.6;
  font-size: 15px;
}
.user .bubble { background: #f8fafc; padding: 12px 20px; border-radius: 0 16px 16px 16px; border: 1px solid #e2e8f0; }

.chat-footer {
  padding: 24px 10%;
  border-top: 1px solid #f1f5f9;
}

.input-container {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  padding: 12px;
  position: relative;
  transition: 0.3s;
}
.input-container:focus-within {
  border-color: #3b82f6;
  box-shadow: 0 0 0 4px rgba(59,130,246,0.1);
}

.input-toolbar { display: flex; gap: 8px; margin-bottom: 8px; align-items: center; }
.t-btn { background: none; border: none; color: #64748b; cursor: pointer; padding: 4px; border-radius: 4px; }
.t-btn:hover { background: #e2e8f0; color: #1e293b; }

.file-tag { font-size: 12px; background: #e2e8f0; padding: 4px 12px; border-radius: 20px; display: flex; align-items: center; gap: 8px; }
.remove { cursor: pointer; font-weight: bold; }

textarea {
  width: 100%;
  height: 80px;
  background: transparent;
  border: none;
  outline: none;
  resize: none;
  font-size: 15px;
  color: #1e293b;
}

.send-btn {
  position: absolute;
  right: 16px;
  bottom: 16px;
  width: 44px; height: 44px;
  background: #3b82f6;
  color: #fff;
  border: none;
  border-radius: 12px;
  display: flex; align-items: center; justify-content: center;
  cursor: pointer;
  transition: 0.2s;
}
.send-btn:hover:not(:disabled) { background: #2563eb; transform: scale(1.05); }
.send-btn:disabled { opacity: 0.5; cursor: not-allowed; }

/* 场景特化样式 - 代码专家 */
.expert-workspace.code { background: #0f172a; color: #f8fafc; }
.expert-workspace.code .expert-sidebar { background: #1e293b; border-right-color: #334155; }
.expert-workspace.code .expert-name { color: #fff; }
.expert-workspace.code .chat-main { background: #0f172a; }
.expert-workspace.code .chat-header { border-bottom-color: #1e293b; }
.expert-workspace.code .input-container { background: #1e293b; border-color: #334155; }
.expert-workspace.code textarea { color: #fff; }
.expert-workspace.code .user .bubble { background: #1e293b; border-color: #334155; color: #fff; }

/* 状态指示器 */
.typing-indicator {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
  color: #3b82f6;
  padding: 10px 20px;
  background: rgba(59, 130, 246, 0.1);
  border: 1px solid rgba(59, 130, 246, 0.2);
  border-radius: 20px;
  width: fit-content;
  margin: 15px 0 15px 56px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  animation: fadeIn 0.4s ease;
  font-weight: 500;
}

.dot-typing {
  display: flex;
  align-items: center;
  gap: 4px;
}

.dot-typing span {
  width: 6px;
  height: 6px;
  background-color: #3b82f6;
  border-radius: 50%;
  display: inline-block;
  animation: dot-pulse 1.2s infinite ease-in-out both;
}

.dot-typing span:nth-child(1) { animation-delay: -0.32s; }
.dot-typing span:nth-child(2) { animation-delay: -0.16s; }

@keyframes dot-pulse {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.3; }
  40% { transform: scale(1.2); opacity: 1; }
}

@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
</style>
