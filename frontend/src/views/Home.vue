<template>
  <div class="app-container" :class="userStore.theme">
    <!-- 侧边栏 -->
    <div class="sidebar" :class="{ 'sidebar-collapsed': isSidebarCollapsed }">
      <div class="sidebar-header">
        <div class="logo-wrapper">
          <span class="logo-text"><span class="logo-highlight">灵犀智守</span></span>
          <button class="collapse-btn" @click="toggleSidebar">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M6 2L2 8L6 14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
            </svg>
          </button>
        </div>
      </div>
      
      <!-- 添加历史聊天列表 -->
      <div class="chat-history">
        <button class="new-chat-btn" @click="startNewChat('general')">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
            <path d="M8 3.33334V12.6667" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
            <path d="M12.6667 8L3.33333 8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
          </svg>
          开启新对话
        </button>
        
        <div class="history-list">
          <div v-for="conversation in conversationStore.conversations" 
               :key="conversation.id"
               :class="['history-item', { active: conversation.id === conversationStore.currentConversationId }]">
            <div class="history-content" @click="handleConversationClick(conversation.id)">
              <div class="history-main">
                <span class="history-title">{{ conversation.title }}</span>
                <span class="history-time">{{ formatTime(new Date(conversation.created_at)) }}</span>
              </div>
              <div class="history-actions" v-if="conversation.id === conversationStore.currentConversationId">
                <button class="action-btn" @click.stop="openRenameModal(conversation)" title="重命名">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                    <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                  </svg>
                </button>
                <button class="action-btn" @click.stop="confirmDelete(conversation.id)" title="删除">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="3 6 5 6 21 6"></polyline>
                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                  </svg>
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 底部个人信息 -->
      <div class="user-section">
        <!-- 【专家中心】：动态渲染专家列表 -->
        <div class="expert-list">
          <div v-for="expert in expertScenes" 
               :key="expert.id" 
               class="ecommerce-link" 
               @click="handleExpertClick(expert)">
            <div class="ecommerce-icon">
              <span class="expert-emoji">{{ expert.icon }}</span>
            </div>
            <span class="ecommerce-text">{{ expert.name }}</span>
            <div class="ecommerce-badge" v-if="expert.id === 'ecommerce'">新</div>
          </div>
        </div>

        <!-- 知识库管理入口 (固定) -->
        <div class="ecommerce-link" @click="goToKnowledge">
          <div class="ecommerce-icon">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <rect width="24" height="24" rx="12" fill="#6366F1" opacity="0.1"/>
              <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" stroke="#6366F1" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
              <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" stroke="#6366F1" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </div>
          <span class="ecommerce-text">知识库管理</span>
        </div>
        
        <div class="user-menu" @click.stop="showUserMenu = !showUserMenu">
          <div class="user-avatar">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
              <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="1.5"/>
              <circle cx="12" cy="9" r="3" stroke="currentColor" stroke-width="1.5"/>
              <path d="M17.9691 20C17.81 17.1085 16.9247 15 12 15C7.07527 15 6.18997 17.1085 6.03087 20" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
            </svg>
          </div>
          <span class="user-text">{{ userStore.username }}</span>
        </div>
        
        <!-- 用户菜单 -->
        <div v-if="showUserMenu" class="user-dropdown">
          <div class="menu-item" @click="handleLogout">
            <svg width="16" height="16" viewBox="0 0 16 16">
              <path d="M6 14H3C2.44772 14 2 13.5523 2 13V3C2 2.44772 2.44772 2 3 2H6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
              <path d="M10 11L14 8L10 5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
              <path d="M14 8H6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
            </svg>
            退出登录
          </div>
        </div>
      </div>
    </div>

    <!-- 添加展开按钮 -->
    <button v-if="isSidebarCollapsed" 
            class="expand-btn" 
            @click="toggleSidebar">
      <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M10 2L14 8L10 14" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
      </svg>
    </button>

    <!-- 主聊天区域 -->
    <div class="chat-container" id="chat-container">
      <div class="chat-content">
        <!-- 初始状态：欢迎消息和输入框在一起居中 -->
        <div v-if="!messages.length && !uploadedFile" class="initial-state">
          <div class="welcome-message">
            <h2>我是 灵犀智守, 很高兴见到你!</h2>
            <p>我可以帮你写代码、读文件、写作各种创意内容，请把你的任务交给我吧~</p>
          </div>
          <div class="chat-input">
            <div class="input-wrapper">
              <input
                v-model="userInput"
                @keyup.enter="sendMessage"
                type="text"
                placeholder="给 灵犀智守 发送消息"
              />
              <div class="button-group">
                <div class="left-buttons">
                  <button 
                    class="tool-btn"
                    :class="{ 'tool-btn-active': isDeepThinking }"
                    @click="toggleDeepThinking"
                  >
                    <div class="icon">🔄</div>
                    深度思考
                  </button>
                  <button 
                    class="tool-btn"
                    :class="{ 'tool-btn-active': isSearching }"
                    @click="toggleSearch"
                  >
                    <div class="icon">🌐</div>
                    {{ isSearching ? '取消搜索' : '联网搜索' }}
                  </button>
                  <button 
                    class="tool-btn"
                    :class="{ 'tool-btn-active': isRagMode }"
                    @click="isRagMode = !isRagMode"
                  >
                    <div class="icon">📚</div>
                    知识库问答
                  </button>
                </div>
                <div class="right-buttons">
                  <button class="tool-btn" @click="$refs.fileInput?.click()">
                    <div class="icon">📎</div>
                  </button>
                  <button 
                    class="send-btn" 
                    :class="{ 'send-btn-active': userInput.trim() }" 
                    :disabled="!userInput.trim()"
                    @click="sendMessage"
                  >
                    <div class="icon">
                      <svg width="14" height="16" viewBox="0 0 14 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path fill-rule="evenodd" clip-rule="evenodd" d="M7 16c-.595 0-1.077-.462-1.077-1.032V1.032C5.923.462 6.405 0 7 0s1.077.462 1.077 1.032v13.936C8.077 15.538 7.595 16 7 16z" fill="currentColor"/>
                        <path fill-rule="evenodd" clip-rule="evenodd" d="M.315 7.44a1.002 1.002 0 0 1 0-1.46L6.238.302a1.11 1.11 0 0 1 1.523 0c.421.403.421 1.057 0 1.46L1.838 7.44a1.11 1.11 0 0 1-1.523 0z" fill="currentColor"/>
                        <path fill-rule="evenodd" clip-rule="evenodd" d="M13.685 7.44a1.11 1.11 0 0 1-1.523 0L6.238 1.762a1.002 1.002 0 0 1 0-1.46 1.11 1.11 0 0 1 1.523 0l5.924 5.678c.42.403.42 1.056 0 1.46z" fill="currentColor"/>
                      </svg>
                    </div>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
        
        <!-- 对话状态或有文件上传时：消息列表在上，输入框在底部 -->
        <div v-else class="chat-state">
          <div class="chat-messages">
            <div v-for="(message, index) in messages" 
                 :key="index"
                 :class="['message', message.role === 'user' ? 'user-message' : 'assistant-message']">
              <div class="message-avatar">
                <!-- 用户头像 -->
                <svg v-if="message.role === 'user'" width="24" height="24" viewBox="0 0 24 24" fill="none">
                  <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="1.5"/>
                  <circle cx="12" cy="9" r="3" stroke="currentColor" stroke-width="1.5"/>
                  <path d="M17.9691 20C17.81 17.1085 16.9247 15 12 15C7.07527 15 6.18997 17.1085 6.03087 20" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
                </svg>
                <!-- AI头像 -->
                <svg v-else width="24" height="24" viewBox="0 0 24 24">
                  <path d="M12 2L20 7V17L12 22L4 17V7L12 2Z" fill="#4b4bff" opacity="0.2"/>
                  <path d="M12 2L20 7V17L12 22L4 17V7L12 2Z" stroke="#4b4bff" stroke-width="1.5"/>
                  <circle cx="12" cy="12" r="3" fill="#4b4bff" opacity="0.2" stroke="#4b4bff" stroke-width="1.5"/>
                </svg>
              </div>
              <div class="message-content">
                <div v-if="message.status === 'thinking'" class="thinking-spinner">
                  <div class="dot"></div>
                  <div class="dot"></div>
                  <div class="dot"></div>
                </div>
                <div v-else v-html="renderMessage(message)" @click="handleMessageClick(message, $event)"></div>
              </div>
            </div>
          </div>
          <div class="chat-input-container">
            <!-- 文件上传状态显示 -->
            <div v-if="uploadedFile" class="uploaded-file-container">
              <div class="file-box">
                <div class="file-icon">
                  <svg width="32" height="32" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg"
                       :data-type="getFileType(uploadedFile.type)">
                    <path d="M7 9C7 6.79086 8.79086 5 11 5L18.6383 5C19.1906 5 19.6383 5.44772 19.6383 6V6.92308C19.6383 9.13222 21.4292 10.9231 23.6383 10.9231H24C24.5523 10.9231 25 11.3708 25 11.9231V23C25 25.2091 23.2091 27 21 27H11C8.79086 27 7 25.2091 7 23V9Z" fill="currentColor"/>
                  </svg>
                </div>
                <div class="file-info">
                  <div class="file-name">{{ uploadedFile.name }}</div>
                  <div class="file-meta">
                    {{ uploadedFile.status === 'uploading' ? '上传中...' : 
                       uploadedFile.status === 'error' ? '上传失败' :
                       `${formatFileSize(uploadedFile.size)}` }}
                  </div>
                </div>
                <button class="delete-btn" @click="handleDeleteFile" title="移除文件">
                  <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                    <path d="M12 4L4 12" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
                    <path d="M4 4L12 12" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
                  </svg>
                </button>
              </div>
            </div>
            
            <!-- 原有的聊天输入框 -->
            <div class="chat-input">
              <div class="input-wrapper">
                <input
                  v-model="userInput"
                  @keyup.enter="sendMessage"
                  type="text"
                  placeholder="给 灵犀智守 发送消息"
                />
                <div class="button-group">
                  <div class="left-buttons">
                    <button 
                      class="tool-btn"
                      :class="{ 'tool-btn-active': isDeepThinking }"
                      @click="toggleDeepThinking"
                    > 
                      <div class="icon">🔄</div>
                      深度思考
                    </button>
                    <button 
                      class="tool-btn"
                      :class="{ 'tool-btn-active': isSearching }"
                      @click="toggleSearch"
                    >
                      <div class="icon">🌐</div>
                      {{ isSearching ? '取消搜索' : '联网搜索' }}
                    </button>
                    <button 
                      class="tool-btn"
                      :class="{ 'tool-btn-active': isRagMode }"
                      @click="isRagMode = !isRagMode"
                    >
                      <div class="icon">📚</div>
                      知识库问答
                    </button>
                  </div>
                  <div class="right-buttons">
                    <button class="tool-btn" @click="$refs.fileInput?.click()">
                      <div class="icon">📎</div>
                    </button>
                    <button 
                      class="send-btn" 
                      :class="{ 'send-btn-active': userInput.trim() }" 
                      :disabled="!userInput.trim()"
                      @click="sendMessage"
                    >
                      <div class="icon">
                        <svg width="14" height="16" viewBox="0 0 14 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                          <path fill-rule="evenodd" clip-rule="evenodd" d="M7 16c-.595 0-1.077-.462-1.077-1.032V1.032C5.923.462 6.405 0 7 0s1.077.462 1.077 1.032v13.936C8.077 15.538 7.595 16 7 16z" fill="currentColor"/>
                          <path fill-rule="evenodd" clip-rule="evenodd" d="M.315 7.44a1.002 1.002 0 0 1 0-1.46L6.238.302a1.11 1.11 0 0 1 1.523 0c.421.403.421 1.057 0 1.46L1.838 7.44a1.11 1.11 0 0 1-1.523 0z" fill="currentColor"/>
                          <path fill-rule="evenodd" clip-rule="evenodd" d="M13.685 7.44a1.11 1.11 0 0 1-1.523 0L6.238 1.762a1.002 1.002 0 0 1 0-1.46 1.11 1.11 0 0 1 1.523 0l5.924 5.678c.42.403.42 1.056 0 1.46z" fill="currentColor"/>
                        </svg>
                      </div>
                    </button>
                  </div>
                </div>
              </div>
            </div>
            <div class="disclaimer-text">内容由 AI 生成，请仔细甄别</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 添加搜索结果面板 -->
    <div v-if="showSearchPanel" class="search-panel">
      <div class="search-panel-header">
        <h3>搜索结果</h3>
        <button class="close-btn" @click="showSearchPanel = false">
          <span>×</span>
        </button>
      </div>
      <div class="search-results-list">
        <div v-for="(result, index) in searchResults" 
             :key="index"
             class="search-result-item"
             :class="{ active: result.isExpanded }">
          <div class="result-header" @click="toggleResultExpand(result)">
            <div class="result-source">
              <img :src="getSourceIcon(result.source)" class="source-icon" />
              <span class="source-name">{{ result.source }}</span>
              <span class="result-date">{{ result.date }}</span>
            </div>
            <div class="result-title">{{ result.title }}</div>
          </div>
          <div v-if="result.isExpanded" class="result-content">
            <div class="result-snippet">{{ result.snippet }}</div>
            <a :href="result.url" target="_blank" class="result-link" @click.stop>查看原文</a>
          </div>
        </div>
      </div>
    </div>

    <!-- 添加搜索结果详情面板 -->
    <div v-if="selectedResult" class="result-detail-panel">
      <div class="detail-header">
        <button class="back-btn" @click="selectedResult = null">
          <span>←</span>
        </button>
        <h3>{{ selectedResult.title }}</h3>
      </div>
      <div class="detail-content">
        <div class="detail-meta">
          <span class="detail-source">{{ selectedResult.source }}</span>
          <span class="detail-date">{{ selectedResult.date }}</span>
        </div>
        <div class="detail-text">{{ selectedResult.snippet }}</div>
        <a :href="selectedResult.url" target="_blank" class="detail-link">查看原文</a>
      </div>
    </div>

    <!-- 隐藏的文件上传输入框 -->
    <input 
      type="file" 
      ref="fileInput"
      @change="handleFileUpload"
      style="display: none"
      multiple
    />
    
    <!-- 重命名对话框 -->
    <div v-if="showRenameModal" class="modal-overlay">
      <div class="modal-content">
        <h3>重命名对话</h3>
        <input 
          v-model="newConversationName" 
          type="text" 
          class="rename-input" 
          placeholder="请输入新名称"
          @keyup.enter="handleRename"
        />
        <div class="modal-actions">
          <button class="cancel-btn" @click="showRenameModal = false">取消</button>
          <button class="confirm-btn" @click="handleRename">确认</button>
        </div>
      </div>
    </div>
    
    <!-- 删除确认对话框 -->
    <div v-if="showDeleteConfirm" class="modal-overlay">
      <div class="modal-content">
        <h3>确认删除</h3>
        <p>确定要删除这个对话吗？此操作无法撤销。</p>
        <div class="modal-actions">
          <button class="cancel-btn" @click="showDeleteConfirm = false">取消</button>
          <button class="delete-btn" @click="handleDelete">删除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted, onUnmounted, watch } from 'vue'
import { marked, Renderer } from 'marked'
import DOMPurify from 'dompurify'
import MarkdownIt from 'markdown-it'
import { ApiService, type Conversation } from '../services/api'
import { AuthService } from '../services/api'
import { useUserStore } from '../stores/user'
import { useConversationStore } from '../stores/conversation'
import type { ChatMessage } from '../types'
import { useRouter } from 'vue-router'

interface StreamResponse {
  content: string
  done: boolean
}

interface ExecutionResponse {
  type: 'conclusion' | 'process' | 'files' | 'cost' | 'error' | 'done'
  content: any
}

interface ExecutionRequest {
  prompt: string
  taskId?: string
}

interface ChatRequest {
  messages: {
    role: string
    content: string
  }[]
}

interface MessageUI {
  role: string
  content: string
  thinking?: string
  conclusion?: string
  process?: string
  files?: {
    files: string[]
    urls: string[]
  }
  cost?: {
    total: number
    details: Record<string, number>
  }
  hasDetails?: boolean
  showDetails?: boolean
  isSearching?: string
}

interface ChatHistory {
  id: number
  title: string
  time: Date
  messages: MessageUI[]
}

interface SearchResult {
  title: string
  url: string
  snippet: string
  date: string
  source: string
  isExpanded?: boolean
}

interface SearchResponse {
  type: 'search_results'
  total: number
  query: string
  results: SearchResult[]
  error?: string
}

// 定义消息类型
interface PopupMessage {
  role: string;
  content: string;
  isLoading?: boolean;
}

const userInput = ref('')
const messages = ref<MessageUI[]>([])
const isSidebarCollapsed = ref(false)
const chatHistory = ref<ChatHistory[]>([])
const currentChatIndex = ref(0)
const currentAgent = ref('openai')
const currentResponse = ref('')
const ws = ref<WebSocket | null>(null)
const isDeepThinking = ref(false)
const thinkStartTime = ref<number | null>(null)
const isSearching = ref(false)
const searchResults = ref<SearchResult[]>([])
const showSearchPanel = ref(false)
const selectedResult = ref<SearchResult | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const uploadedFileInfo = ref<{
  name: string;
  type: string;
  size: number;
} | null>(null)
const uploadStatus = ref<{
  isUploading: boolean;
  fileName: string;
} | null>(null)
const uploadedFile = ref<{
  name: string;
  size: number;
  type: string;
  status: 'uploading' | 'success' | 'error';
} | null>(null)
const isRagMode = ref(false)
const currentIndexId = ref<string | null>(null)
const currentConversationId = ref<number | null>(null)

const md = new MarkdownIt({
  breaks: true,
  linkify: true,
  typographer: true
})

const scrollToBottom = async () => {
  await nextTick()
  const container = document.querySelector('.chat-container')
  if (container) {
    // 使用平滑滚动
    container.scrollTo({
      top: container.scrollHeight,
      behavior: 'smooth'
    })
  }
}

const userStore = useUserStore()
const conversationStore = useConversationStore()

// 对话重命名相关变量
const showRenameModal = ref(false)
const conversationToRename = ref<Conversation | null>(null)
const newConversationName = ref('')



// 对话删除相关变量
const showDeleteConfirm = ref(false)
const conversationIdToDelete = ref<number | null>(null)

const router = useRouter()
const expertScenes = ref<any[]>([]) // 【新增】：存储专家场景
const currentScene = ref('general') // 【新增】：跟踪当前会话场景

// 前往电商客服页面
const goToEcommerce = () => {
  router.push('/ecommerce')
}

// 前往知识库管理页面
const goToKnowledge = () => {
  router.push('/knowledge')
}

// 【新增】：点击专家处理
const handleExpertClick = (expert: any) => {
  if (expert.id === 'ecommerce') {
    goToEcommerce()
  } else {
    // 其他专家（代码助手、销售助手等）：跳转到专有的专家座舱页面
    router.push(`/expert/${expert.id}`)
  }
}

// --- 生命周期状态初始化 ---
onMounted(async () => {
  try {
    // 1. 获取用户信息
    const userInfo = await AuthService.getUserInfo()
    userStore.setUserInfo(userInfo)
    
    // 2. 加载专家列表
    const allScenes = await ApiService.getScenes()
    expertScenes.value = allScenes.filter((s: any) => s.id !== 'general')
    
    // 3. 加载历史列表
    await conversationStore.loadUserConversations()
  } catch (error) {
    console.error('初始化失败:', error)
  }
})

/**
 * 【开启新会话】：用户点击“+ 开启新对话”按钮时触发。
 * 作用：清空当前屏幕的消息，并在数据库中预占位一个新的 ID。
 */
const startNewChat = async (scene: string = 'general') => {
  try {
    // 如果已经有对话且内容为空，且场景一致，不重复操作
    if (messages.value.length === 0 && currentScene.value === scene) return

    messages.value = []
    currentScene.value = scene // 设置当前场景
    await conversationStore.createNewConversation()
    scrollToBottom()
  } catch (error) {
    console.error('无法开启新对话:', error)
  }
}

/** 重命名相关逻辑 */
const openRenameModal = (conversation: any) => {
  conversationToRename.value = conversation
  newConversationName.value = conversation.title
  showRenameModal.value = true
}

const handleRename = async () => {
  if (!conversationToRename.value || !newConversationName.value.trim()) return
  try {
    await conversationStore.updateConversationName(
      conversationToRename.value.id, 
      newConversationName.value.trim()
    )
    showRenameModal.value = false
  } catch (error) {
    console.error('重命名失败:', error)
  }
}

/** 删除相关逻辑 */
const confirmDelete = (id: number) => {
  conversationIdToDelete.value = id
  showDeleteConfirm.value = true
}

const handleDelete = async () => {
  if (conversationIdToDelete.value === null) return
  try {
    await conversationStore.deleteConversation(conversationIdToDelete.value)
    showDeleteConfirm.value = false
  } catch (error) {
    console.error('删除失败:', error)
  }
}

const handleConversationClick = async (id: number) => {
  if (id === conversationStore.currentConversationId) return
  await conversationStore.loadConversationMessages(id)
  // 同步 messages 到本地 ref 以渲染
  messages.value = [...conversationStore.currentMessages]
  scrollToBottom()
}

const loadChat = (index: number) => {
  currentChatIndex.value = index
  messages.value = [...chatHistory.value[index].messages]
  scrollToBottom()
}

// ... 格式化工具 ...

/** 渲染消息内容 */
const renderMessage = (message: any) => {
  if (!message || !message.content) return ''
  // 深度思考模式下，特殊处理 <think> 标签
  let content = message.content
  if (message.type === 'think') {
    return `<div class="thinking-process">${md.render(content)}</div>`
  }
  
  // 关键修复：如果内容以特有的联网搜索容器开头，说明它已经是拼接好的 HTML（包含 md.render 渲染后的正文），
  // 绝不能再次经由 markdown-it 渲染，否则标签会被转义显示为明文。
  if (content.trim().startsWith('<div class="search-loading-container">')) {
    return content
  }

  return md.render(content)
}

/** 格式化日期显示 */
const formatTime = (date: Date) => {
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  
  if (diff < 60 * 1000) return '刚刚'
  if (diff < 60 * 60 * 1000) return `${Math.floor(diff / (60 * 1000))}分钟前`
  if (diff < 24 * 60 * 60 * 1000) return `${Math.floor(diff / (60 * 60 * 1000))}小时前`
  
  return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
}

/**
 * 【流式响应处理器】：这是前端最核心的实时逻辑。
 * 它不断从后端提供的 Reader 中读取数据块（Chunk），
 * 实时解析 SSE 协议并将内容追加到对话界面。
 */
const handleStreamResponse = async (reader: ReadableStreamDefaultReader<Uint8Array>, 
                                  onData: (content: string) => void) => {
  const decoder = new TextDecoder()
  
  while (true) {
    // 阻塞式读取：等待后端推送下一个数据包
    const { done, value } = await reader.read()
    if (done) break
    
    // 将二进制字节流转为字符串
    const text = decoder.decode(value)
    // 按 SSE 协议格式拆分行
    const lines = text.split('\n')
    
    for (const line of lines) {
      // 过滤协议前缀 "data: "
      if (!line.startsWith('data: ')) continue
      
      const content = line.slice(6)
      if (content === '[DONE]') continue

      // 执行回调：通常是将 content 追加到当前 AI 消息的末尾
      onData(content)
      // 【重点】：由于 AI 是逐字输出，消息区域会变长，
      // 我们必须强行将滚动条拉到底部，以保证用户总能看到最新生成的文字。
      scrollToBottom()
    }
  }
}

// 处理搜索请求
const handleSearch = async (reader: ReadableStreamDefaultReader<Uint8Array>) => {
  if (!reader) throw new Error('No reader available')

  let currentContent = ''
  const decoder = new TextDecoder()

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      const chunk = decoder.decode(value)
      const lines = chunk.split('\n')

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        
        const content = line.slice(6).trim()
        if (!content || content === '[DONE]') continue

        try {
          const data = JSON.parse(content)
          
          switch (data.type) {
            case 'search_start':
              // 显示"正在联网检索"
              messages.value.push({
                role: 'assistant' as const,
                content: `<div class="search-loading-container">
                  <div class="search-loading-text">🔍 正在联网检索...</div>
                </div>
                <div class="model-response"></div>`,
                isSearching: 'true'
              })
              break

            case 'search_results':
              // 处理搜索结果
              searchResults.value = data.results.map((result: any) => ({
                ...result,
                date: new Date().toLocaleDateString('zh-CN'),
                source: new URL(result.url).hostname,
                isExpanded: false
              }))
              
              // 更新搜索状态消息
              const lastMessage = messages.value[messages.value.length - 1]
              if (lastMessage && lastMessage.isSearching === 'true') {
                const modelResponseDiv = lastMessage.content.indexOf('<div class="model-response">')
                if (modelResponseDiv !== -1) {
                  const beforeResponse = lastMessage.content.slice(0, modelResponseDiv)
                  lastMessage.content = beforeResponse.replace(
                    '正在联网检索...',
                    '联网检索完成，点击查看结果'
                  ) + lastMessage.content.slice(modelResponseDiv)
                }
              }
              break

            case 'direct_answer':
              // 隐藏搜索提示，显示直接回答
              messages.value.push({
                role: 'assistant' as const,
                content: ''
              })
              break

            case 'direct_content':
              // 更新最后一条消息的内容
              const message = messages.value[messages.value.length - 1]
              if (message && message.role === 'assistant') {
                message.content += data.content
              }
              break

            default:
              // 处理普通文本内容
              const cleanContent = content.replace(/^"|"$/g, '').replace(/\\n/g, '\n')
              currentContent += cleanContent

              // 更新消息内容
              const currentMessage = messages.value[messages.value.length - 1]
              if (currentMessage && currentMessage.isSearching === 'true') {
                const modelResponseDiv = currentMessage.content.indexOf('<div class="model-response">')
                if (modelResponseDiv !== -1) {
                  const beforeResponse = currentMessage.content.slice(0, modelResponseDiv + '<div class="model-response">'.length)
                  currentMessage.content = beforeResponse + md.render(currentContent) + '</div>'
                }
              }
          }

          scrollToBottom()
        } catch (e) {
          console.error('Error parsing message:', e)
        }
      }
    }
  } catch (error) {
    console.error('Error:', error)
    messages.value[messages.value.length - 1].content = '抱歉，搜索时发生了错误，请稍后重试。'
  }
}

// 修改 sendMessage 中的搜索部分
const sendMessage = async () => {
  if (!userInput.value.trim()) return

  try {
    // 【新增】：如果当前没有会话 ID（说明是刚刷新的首条消息），则在此刻动态创建
    if (!conversationStore.currentConversationId) {
      await conversationStore.createNewConversation()
    }

    const userMessage = {
      role: 'user' as const,
      content: userInput.value
    }
    messages.value.push(userMessage)
    userInput.value = ''

    // 使用全新的 Universal 统一接入点，完全解耦，支持“联网+深度思考”双开！
    const reader = await ApiService.chatUniversal(
      [userMessage], 
      conversationStore.currentConversationId!, 
      { 
        webSearch: isSearching.value, 
        deepThinking: isDeepThinking.value,
        taskId: currentIndexId.value || undefined,
        scene: currentScene.value
      }
    )
    
    if (!reader) throw new Error('No reader available')
    
    // 无论哪种模式，统一接入已融合智能解析的 handleChatStream 执行链路
    await handleChatStream(reader)
    
    // 清理已上传文件状态，让它从输入框消失
    handleDeleteFile()

    await scrollToBottom()
    // 发送消息后刷新会话列表
    await conversationStore.loadUserConversations()
  } catch (error) {
    console.error('Error:', error)
    messages.value.push({
      role: 'assistant' as const,
      content: '抱歉，发生了错误，请稍后重试。'
    })
  }
}

const selectAgent = (agent: string) => {
  if (agent === 'TwoAgentChat') {
    messages.value = []
    messages.value.push({
      role: 'assistant',
      content: '已切换到 TwoAgentChat 模式。请描述您的任务，我会协助您完成。'
    })
  }
  currentAgent.value = agent
}

const toggleSidebar = () => {
  isSidebarCollapsed.value = !isSidebarCollapsed.value;
}

const toggleDeepThinking = () => {
  isDeepThinking.value = !isDeepThinking.value;
}

const toggleSearch = () => {
  isSearching.value = !isSearching.value
}

// 监听消息变化
watch(messages, () => {
  scrollToBottom()
}, { deep: true })

// 添加 ResizeObserver 来监听内容高度变化
onMounted(() => {
  const container = document.querySelector('.chat-container')
  if (container) {
    const resizeObserver = new ResizeObserver(() => {
      scrollToBottom()
    })
    
    resizeObserver.observe(container)
    
    // 组件卸载时清理
    onUnmounted(() => {
      resizeObserver.disconnect()
    })
  }
})

// 添加获取图标的方法
const getSourceIcon = (source: string) => {
  // 这里可以根据不同来源返回不同的图标URL
  return `https://www.google.com/s2/favicons?domain=${source}`
}

// 修改处理搜索结果的逻辑
const handleSearchResults = (results: SearchResult[]) => {
  searchResults.value = results.map(result => ({
    ...result,
    date: new Date().toLocaleDateString('zh-CN'),
    source: new URL(result.url).hostname,
    isExpanded: false
  }));
  
  // 更新搜索状态消息
  const lastMessage = messages.value[messages.value.length - 1];
  if (lastMessage && lastMessage.isSearching === 'true') {
    const modelResponseDiv = lastMessage.content.indexOf('<div class="model-response">');
    if (modelResponseDiv !== -1) {
      const beforeResponse = lastMessage.content.slice(0, modelResponseDiv);
      lastMessage.content = beforeResponse.replace(
        '正在联网检索...',
        '联网检索完成，点击查看结果'
      ) + lastMessage.content.slice(modelResponseDiv);
    }
    lastMessage.isSearching = 'false';
  }
  
  // 不自动显示搜索面板
  showSearchPanel.value = false;
};

// 添加切换展开状态的方法
const toggleResultExpand = (result: SearchResult) => {
  result.isExpanded = !result.isExpanded
}

// 修改消息点击事件处理
const handleMessageClick = (message: MessageUI, event: MouseEvent) => {
  // 检查点击的元素是否包含搜索完成的文本
  const clickedElement = event.target as HTMLElement;
  const searchContainer = clickedElement.closest('.search-loading-container');
  
  if (searchContainer && searchResults.value.length > 0) {
    showSearchPanel.value = true;
  }
};

const handleFileUpload = async (event: Event) => {
  const input = event.target as HTMLInputElement
  if (!input.files?.length) return
  
  const userId = localStorage.getItem('user_id')
  if (!userId) {
    console.error('No user ID found')
    return
  }

  // 创建 FormData
  const formData = new FormData()
  for (const file of input.files) {
    formData.append('files', file) // 后端接收的是 List[UploadFile]，字段名为 files
  }
  
  // 设置上传中状态 (仅展示第一个文件作为演示)
  const firstFile = input.files[0]
  uploadedFile.value = {
    name: firstFile.name,
    size: firstFile.size,
    type: firstFile.type,
    status: 'uploading'
  }
  
  try {
    const response = await fetch('http://localhost:8000/api/v1/import/upload', {
      method: 'POST',
      body: formData
    })
    
    if (!response.ok) {
      throw new Error('Upload failed')
    }
    
    const result = await response.json()
    
    if (result.code === 0) {
      // 成功
      if (uploadedFile.value) {
        uploadedFile.value.status = 'success'
      }
      // 记录任务 ID 或 索引 ID (后端返回的是 task_ids)
      if (result.task_ids && result.task_ids.length > 0) {
        currentIndexId.value = result.task_ids[0]
      }
    } else {
       throw new Error(result.message || 'Unknown error')
    }
    
  } catch (err: any) {
    console.error('Upload failed:', err)
    if (uploadedFile.value) {
      uploadedFile.value.status = 'error'
    }
    currentIndexId.value = null
  }
  
  input.value = ''
}

// 格式化文件大小的辅助函数
const formatFileSize = (bytes: number) => {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

// 添加删除文件的方法
const handleDeleteFile = () => {
  uploadedFile.value = null
  currentIndexId.value = null
}

// 添加获取文件类型的方法
const getFileType = (mimeType: string) => {
  if (mimeType.includes('pdf')) return 'pdf'
  if (mimeType.includes('word')) return 'doc'
  if (mimeType.includes('excel') || mimeType.includes('spreadsheet')) return 'xls'
  if (mimeType.includes('powerpoint') || mimeType.includes('presentation')) return 'ppt'
  if (mimeType.includes('text')) return 'txt'
  if (mimeType.includes('image')) return 'image'
  return 'default'
}

const handleLogout = () => {
  AuthService.logout()
}

const showUserMenu = ref(false)

// 关闭菜单的点击外部处理
const handleClickOutside = (event: MouseEvent) => {
  const target = event.target as HTMLElement
  if (!target.closest('.user-menu')) {
    showUserMenu.value = false
  }
}

onMounted(() => {
  document.addEventListener('click', handleClickOutside)
})

onUnmounted(() => {
  document.removeEventListener('click', handleClickOutside)
})

const handleSubmit = async () => {
  if (!userInput.value.trim()) return

  try {
    // 如果没有当前会话ID，先创建新会话
    if (!currentConversationId.value) {
      currentConversationId.value = await ApiService.createConversation()
    }

    // 添加用户消息
    const userMessage = {
      role: 'user' as const,
      content: userInput.value
    }
    messages.value.push(userMessage)
    userInput.value = ''

    // 如果开启了搜索模式
    if (isSearching.value) {
      const reader = await ApiService.search([userMessage], currentConversationId.value)
      if (!reader) throw new Error('No reader available')
      await handleSearch(reader)
    } else if (isDeepThinking.value) {
      const reader = await ApiService.reason([userMessage], currentConversationId.value)
      if (!reader) throw new Error('No reader available')
      await handleChatStream(reader)
    } else {
      const reader = await ApiService.chat([userMessage], currentConversationId.value)
      if (!reader) throw new Error('No reader available')
      await handleChatStream(reader)
    }

    // 发送消息后刷新会话列表
    await conversationStore.loadUserConversations()
  } catch (error) {
    console.error('Error:', error)
    messages.value.push({
      role: 'assistant' as const,
      content: '抱歉，发生了错误，请稍后重试。'
    })
  }
}

// 处理新会话按钮点击
const handleNewConversation = async () => {
  try {
    // 创建新会话
    currentConversationId.value = await ApiService.createConversation()
    // 清空消息
    messages.value = []
    userInput.value = ''
  } catch (error) {
    console.error('Error creating new conversation:', error)
  }
}

const handleChatStream = async (reader: ReadableStreamDefaultReader<Uint8Array>) => {
  try {
    const currentIsSearching = isSearching.value; // 快照当前检索状态
    
    // 智能初始化消息气泡：如果是联网搜索，预置特有容器；如果是普通或深度思考，预置空
    const initialContent = currentIsSearching 
      ? `<div class="search-loading-container">
          <div class="search-loading-text">🔍 正在联网检索...</div>
         </div>
         <div class="model-response"></div>` 
      : '';

    messages.value.push({
      role: 'assistant',
      content: initialContent,
      thinking: '', // 累积思考过程
      fullResponse: '', // 【新增】：累积最终答复文本
      isSearching: currentIsSearching ? 'true' : undefined
    })
    
    let hasResponse = false;
    
    // 使用ApiService通用流处理器
    await ApiService.handleChatStream(reader, (chunk) => {
      const lastMessage = messages.value[messages.value.length - 1]
      if (!lastMessage) return;

      // 关键扩展 1：捕获并自动处理全网搜索结果的 UI 更新
      if (chunk.type === 'search_results' && chunk.searchResults) {
         handleSearchResults(chunk.searchResults);
         return;
      }

      // 清理内容的闭包助手
      const cleanChunkContent = (content: string) => {
        if (!content) return '';
        return content
          .replace(/^data:\s*/g, '')
          .replace(/^["']|["']$/g, '')
          .replace(/\\n/g, '\n')
          .replace(/\\"/g, '"')
          .replace(/""/g, '')
          .trim();
      };
      
      // 【修正关键Bug】：改用 += 符号进行累加！之前版本误用了 = 导致每次都被最新Token覆盖清空。
      const cleanContent = cleanChunkContent(chunk.content);
      if (!cleanContent) return;

      if (chunk.type === 'think') {
        // 关键修正：由于 api.ts 传递的 content 已经自动携带了全量累计历史，
        // 此处直接使用 '=' 覆盖即可，绝不可使用 '+='，否则会导致指数级重复！
        lastMessage.thinking = cleanContent;
      } else if (chunk.type === 'response') {
        hasResponse = true;
        lastMessage.fullResponse = cleanContent;
      }

      // 【核心拼装逻辑】：动态构建最终展示的 Content 字符串
      let finalBody = '';
      const rawThinking = lastMessage.thinking || '';
      const rawResponse = lastMessage.fullResponse || ''; 

      // 场景A：深度思考开启中，组合思考过程
      if (isDeepThinking.value && rawThinking) {
         finalBody = `### 思考过程\n\n${rawThinking}\n\n---\n\n${rawResponse || '正在构思最终答案...'}`;
      } else {
         // 场景B：常规直出（即便开启了深度思考，若模型本身没吐出 <think> 标签，也会走此通道保障回答正常透出）
         finalBody = rawResponse;
      }

      // 【终极渲染控制】：如果是在线搜索模式，必须把最终渲染完的 Body 包裹进 search 专属容器内！
      if (currentIsSearching) {
         // 截取前置容器的 HTML（这里包含“正在检索”或“检索完成”的即时状态文本）
         const existingHtml = lastMessage.content;
         const modelResponseSplitter = '<div class="model-response">';
         const splitterIdx = existingHtml.indexOf(modelResponseSplitter);
         
         if (splitterIdx !== -1) {
             // 复用当前的头部状态 HTML 区域
             const beforeRegion = existingHtml.slice(0, splitterIdx + modelResponseSplitter.length);
             // 塞入 Markdown 渲染后的核心文本，并补齐闭合标签
             lastMessage.content = beforeRegion + md.render(finalBody) + '</div>';
         } else {
             // 防御性兜底
             lastMessage.content = `<div class="search-loading-container"><div class="search-loading-text">🔍 检索完成，正在生成回复</div></div><div class="model-response">${md.render(finalBody)}</div>`;
         }
      } else {
         // 常规对话模式：直接存放纯文本/带Markdown的Body（renderMessage会自动负责它的后期渲染）
         lastMessage.content = finalBody;
      }
    })
    
    await scrollToBottom()
  } catch (error) {
    console.error('Error handling chat stream:', error)
    const lastMessage = messages.value[messages.value.length - 1]
    lastMessage.content = '抱歉，发生了错误，请稍后重试。'
  }
}

// 对话管理逻辑已在上文通过 store 实现，此处移除冗余定义以解决冲突

// 切换聊天弹窗显示
const toggleChatPopup = () => {
  showChatPopup.value = !showChatPopup.value
}

// 发送弹窗消息
const sendPopupMessage = async () => {
  if (!popupInput.value.trim()) return
  
  // 添加用户消息
  popupMessages.value.push({
    role: 'user',
    content: popupInput.value
  })
  
  const userQuestion = popupInput.value
  popupInput.value = ''
  
  try {
    // 显示加载状态
    popupMessages.value.push({
      role: 'assistant',
      content: '正在思考...',
      isLoading: true
    })
    
    // 获取用户ID
    const userId = localStorage.getItem('user_id')
    if (!userId) {
      throw new Error('用户ID不存在')
    }
    
    // 调用LangGraph接口
    const formData = new FormData()
    formData.append('query', userQuestion)
    formData.append('user_id', userId)
    if (conversationStore.currentConversationId) {
       formData.append('session_id', conversationStore.currentConversationId.toString())
    }
    
    const response = await fetch('http://localhost:8000/api/v1/chat/query', {
      method: 'POST',
      body: formData
    })
    
    if (!response.ok) {
      throw new Error('请求失败: ' + response.statusText)
    }
    
    // 移除加载消息
    const loadingMsgIndex = popupMessages.value.findIndex(msg => msg.isLoading)
    if (loadingMsgIndex !== -1) {
      popupMessages.value.splice(loadingMsgIndex, 1)
    }
    
    // 检查响应类型
    const contentType = response.headers.get('Content-Type')
    
    // 如果是流式响应
    if (contentType && contentType.includes('text/event-stream')) {
      // 添加一个空的助手消息
      popupMessages.value.push({
        role: 'assistant',
        content: ''
      })
      
      // 获取reader
      const reader = response.body?.getReader()
      if (!reader) throw new Error('无法读取响应流')
      
      // 处理流
      await handlePopupChatStream(reader)
    } else {
      // 非流式响应，处理JSON
      const result = await response.json()
      popupMessages.value.push({
        role: 'assistant',
        content: result.answer || result.response || '抱歉，我无法处理您的请求。'
      })
    }
  } catch (error) {
    console.error('发送消息失败:', error)
    
    // 移除加载消息
    const loadingMsgIndex = popupMessages.value.findIndex(msg => msg.isLoading)
    if (loadingMsgIndex !== -1) {
      popupMessages.value.splice(loadingMsgIndex, 1)
    }
    
    // 显示错误消息
    popupMessages.value.push({
      role: 'assistant',
      content: '抱歉，发生了错误，请稍后再试。'
    })
  }
}

// 处理弹窗的聊天流
const handlePopupChatStream = async (reader: ReadableStreamDefaultReader<Uint8Array>) => {
  const decoder = new TextDecoder()
  let currentContent = ''
  
  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
  
      const chunk = decoder.decode(value)
      const lines = chunk.split('\n')
      
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        
        const content = line.slice(6) // 移除 'data: ' 前缀
        if (content === '[DONE]') continue
        
        // 处理所有可能的换行符形式
        if (content === '"\\n\\n"' || content === '"\n\n"' || content === '\n\n') {
          currentContent += '\n\n'
          continue
        }
        
        // 移除引号
        let cleanedContent = content
        if (cleanedContent.startsWith('"') && cleanedContent.endsWith('"')) {
          cleanedContent = cleanedContent.slice(1, -1)
        }
        
        // 处理转义的换行符
        cleanedContent = cleanedContent.replace(/\\n\\n/g, '\n\n').replace(/\\n/g, '\n')
  
        // 添加到当前内容
        currentContent += cleanedContent
        
        // 更新最后一条消息的内容
        const lastMessage = popupMessages.value[popupMessages.value.length - 1]
        lastMessage.content = currentContent
      }
    }
  } catch (error) {
    console.error('Error handling chat stream:', error)
    const lastMessage = popupMessages.value[popupMessages.value.length - 1]
    lastMessage.content = '抱歉，发生了错误，请稍后重试。'
  }
}

// 格式化弹窗消息 - 使用pre-wrap样式确保换行显示
const formatPopupMessage = (content: string) => {
  if (!content) return ''
  return content
}
</script>

<style>
/* 添加全局样式 */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  margin: 0;
  padding: 0;
  overflow: hidden;
}
.uploaded-file-container {
  padding: 12px;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 12px;
  margin-bottom: 12px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  animation: slideIn 0.3s ease;
}

.file-box {
  display: flex;
  align-items: center;
  gap: 12px;
  position: relative;
}

.file-icon {
  color: #4b4bff;
  display: flex;
  align-items: center;
  justify-content: center;
}

.file-info {
  flex: 1;
  min-width: 0;
}

.file-name {
  color: #ececf1;
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.file-meta {
  color: #666;
  font-size: 12px;
  margin-top: 2px;
}

.delete-btn {
  background: rgba(255, 255, 255, 0.1);
  border: none;
  color: #999;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.2s;
}

.delete-btn:hover {
  background: rgba(255, 77, 79, 0.2);
  color: #ff4d4f;
}

@keyframes slideIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>

<style scoped>
/* 根容器 */
.app-container {
  display: flex;
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  background-color: #1e1e1e;
}

.app-container.light {
  background-color: #ffffff;
  color: #333333;
}

.app-container.light .sidebar {
  background-color: #f5f5f5;
  border-right-color: #e0e0e0;
}

.app-container.light .chat-input {
  background-color: #f5f5f5;
}

.app-container.light input {
  color: #333333;
}

/* 左侧栏 */
.sidebar {
  width: 260px;
  height: 100vh;
  background-color: #2d2d2d;
  border-right: 1px solid #333;
  display: flex;
  flex-direction: column;
  transition: width 0.3s ease;
}

.sidebar-collapsed {
  width: 0;
}

/* 右侧聊天区域 */
.chat-container {
  flex: 1;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #1e1e1e;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: #4a4a4a #1e1e1e;
}

/* 聊天内容区域 */
.chat-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  transition: all 0.3s ease;
  overflow-y: visible;
  position: relative;
}

.chat-container::-webkit-scrollbar {
  width: 8px;
  position: absolute;
  right: 0;
}

.chat-container::-webkit-scrollbar-track {
  background: #1e1e1e;
}

.chat-container::-webkit-scrollbar-thumb {
  background-color: #4a4a4a;
  border-radius: 4px;
  border: 2px solid #1e1e1e;
}

.chat-container::-webkit-scrollbar-thumb:hover {
  background-color: #666;
}

/* 初始状态样式 */
.initial-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 40px;
  margin: auto;
  width: 100%;
  max-width: 600px;
  opacity: 1;
  transform: translateY(0);
  transition: all 0.3s ease;
}

/* 对话状态样式 */
.chat-state {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 800px;
  margin: 0 auto;
  padding: 20px;
  min-height: 100%;
  position: relative;
}

@keyframes slideUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 消息区域样式 */
.chat-messages {
  flex: 1;
  padding-bottom: 280px; /* 增加更多底部padding，确保内容不被遮挡 */
}

.chat-input-container {
  position: fixed;
  bottom: 0;
  left: calc(50% + 130px); /* 考虑侧边栏宽度的一半 (260px / 2 = 130px) */
  transform: translateX(-50%);
  width: 100%;
  max-width: 800px;
  background-color: #1e1e1e;
  padding: 0 20px 20px; /* 修改padding */
  border-top: 1px solid #333;
  z-index: 10;
  transition: left 0.3s ease; /* 添加过渡效果 */
}

/* 当侧边栏收起时的样式 */
.sidebar-collapsed ~ .chat-container .chat-input-container {
  left: 50%; /* 侧边栏收起时回到中间 */
}

.chat-input {
  width: 100%;
  margin-bottom: 8px;
  transition: all 0.3s ease;
}

.chat-input .input-wrapper {
  max-width: 800px;
}

.disclaimer-text {
  text-align: center;
  color: #666;
  font-size: 12px;
  padding: 4px 0;
}

/* 聊天框样式 */
.center-chat-box {
  display: flex;
  flex-direction: column;
  gap: 40px;
  width: 100%;
  max-width: 600px;
}

/* 欢迎消息样式 */
.welcome-message {
  text-align: center;
}

.welcome-message h2 {
  color: #fff;
  font-size: 24px;
  margin: 0;
  font-weight: normal;
}

.welcome-message p {
  color: #666;
  font-size: 13px;
  margin: 0;
  margin-top: 2px;
}

/* 消息样式 */
.message {
  padding: 12px 20px;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  width: 100%;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 用户消息样式 */
.user-message {
  background-color: #1e1e1e;
  flex-direction: row-reverse;
}

/* AI消息样式 */
.assistant-message {
  background: none;
}

/* 头像样式 */
.message-avatar {
  width: 24px;
  height: 24px;
  flex-shrink: 0;
}

.user-message .message-avatar {
  color: #666;
}

/* 消息内容样式 */
.message-content {
  font-size: 14px;
  line-height: 1.6;
  color: #fff;
}

/* Markdown 表格样式：深色主题下确保边框可见 */
.message-content :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin: 12px 0;
  font-size: 13px;
}

.message-content :deep(th),
.message-content :deep(td) {
  border: 1px solid rgba(255, 255, 255, 0.25);
  padding: 8px 12px;
  text-align: left;
}

.message-content :deep(th) {
  background-color: rgba(255, 255, 255, 0.1);
  font-weight: 600;
  color: #e0e0ff;
}

.message-content :deep(tr:nth-child(even)) {
  background-color: rgba(255, 255, 255, 0.04);
}

.message-content :deep(tr:hover) {
  background-color: rgba(255, 255, 255, 0.08);
}

/* 底部个人信息样式 */
.user-section {
  padding: 16px;
  border-top: 1px solid #333;
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.user-menu {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  cursor: pointer;
  border-radius: 6px;
  transition: all 0.2s;
  color: #fff;
}

.user-menu:hover {
  background-color: rgba(255, 255, 255, 0.1);
}

.arrow-icon {
  transition: transform 0.2s;
}

.user-menu:hover .arrow-icon {
  transform: rotate(180deg);
}

.user-dropdown {
  position: absolute;
  bottom: 100%;
  left: 0;
  right: 0;
  background: #2d2d2d;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 -4px 12px rgba(0, 0, 0, 0.2);
  margin: 0 8px 8px;
  z-index: 1000;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  color: #fff;
  cursor: pointer;
  transition: all 0.2s;
}

.menu-item:hover {
  background: rgba(255, 255, 255, 0.1);
}

.menu-item:last-child {
  color: #ff4b4b;
}

.menu-item:last-child:hover {
  background: rgba(255, 75, 75, 0.1);
}

.user-avatar {
  width: 24px;
  height: 24px;
  color: #888;
}

.user-text {
  font-size: 14px;
  color: #fff;
}

/* 侧边栏样式 */
.sidebar-header {
  padding: 16px;
  border-bottom: 1px solid #333;
}

.logo-wrapper {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
}

.logo-text {
  color: #fff;
  font-size: 18px;
  font-weight: 500;
  letter-spacing: 0.5px;
  background: linear-gradient(90deg, #fff 0%, #e0e0e0 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.logo-highlight {
  background: linear-gradient(90deg, #4b4bff 0%, #6b6bff 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  font-weight: 600;
}

.collapse-btn {
  background: none;
  border: none;
  color: #666;
  padding: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.collapse-btn:hover {
  color: #fff;
  background: rgba(255, 255, 255, 0.1);
}

.agents-list {
  padding: 1rem 0;
  overflow-y: auto;
}

.agent-item {
  display: flex;
  align-items: center;
  padding: 0.8rem 1rem;
  cursor: pointer;
  transition: background-color 0.2s;
  gap: 0.8rem;
}

.agent-item:hover {
  background-color: #363636;
}

.agent-item.active {
  background-color: #4a4eff33;
}

.agent-icon {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.2rem;
}

.agent-name {
  font-size: 0.9rem;
  color: #fff;
}

.new-chat-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin: 0 16px;
  padding: 8px 12px;
  font-size: 13px;
  color: #fff;
  background-color: #4b4bff;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.new-chat-btn:hover {
  background-color: #3a3aff;
}

.new-chat-btn svg {
  width: 14px;
  height: 14px;
  color: #fff;
  opacity: 1;
}

/* 输入框容器样式 */
.input-wrapper {
  width: 100%;
  background-color: #2d2d2d;
  border-radius: 25px;
  padding: 12px 16px;
}

input {
  width: 100%;
  background: none;
  border: none;
  color: #fff;
  font-size: 14px;
  outline: none;
  padding: 8px 0;
  margin-bottom: 4px;
}

input::placeholder {
  color: #666;
}

/* 按钮组样式 */
.button-group {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
}

.left-buttons, .right-buttons {
  display: flex;
  gap: 8px;
  align-items: center;
}

.tool-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  background: none;
  border: none;
  color: #888;
  padding: 4px 8px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
  border-radius: 4px;
}

.tool-btn:hover {
  color: #fff;
  background: rgba(75, 75, 255, 0.1);
}

.tool-btn-active {
  color: #4b4bff !important;
  background: rgba(75, 75, 255, 0.1);
}

.tool-btn-active:hover {
  background: rgba(75, 75, 255, 0.2);
}

.send-btn {
  background: none;
  border: none;
  padding: 8px;
  cursor: pointer;
  color: #666;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.send-btn:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.send-btn-active {
  color: #4b4bff;
}

.send-btn-active:hover {
  color: #3a3aff;
}

.send-btn .icon {
  width: 16px;
  height: 16px;
}

/* 空状态样式调整 */
.empty-state {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100%;
  padding: 1rem;
}

.empty-state-content {
  background: none;
  padding: 0;
  box-shadow: none;
  width: 100%;
  max-width: 600px;
}

.empty-state-content h3 {
  color: #fff;
  font-size: 1rem;
  margin-bottom: 0.3rem;
}

.empty-state-content p {
  color: #666;
  font-size: 0.9rem;
  margin-bottom: 1.5rem;
}

.empty-state-content .input-wrapper {
  margin-top: 0;
}

/* 工具提示样式 */
.tool-btn .tooltip {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  background-color: #4a4a4a;
  color: #fff;
  padding: 0.3rem 0.6rem;
  border-radius: 4px;
  font-size: 0.8rem;
  white-space: nowrap;
  opacity: 0;
  visibility: hidden;
  transition: all 0.2s;
  margin-bottom: 0.5rem;
  pointer-events: none;
}

.tool-btn:hover .tooltip {
  opacity: 1;
  visibility: visible;
}

.tool-btn .tooltip::after {
  content: '';
  position: absolute;
  top: 100%;
  left: 50%;
  transform: translateX(-50%);
  border-width: 4px;
  border-style: solid;
  border-color: #4a4a4a transparent transparent transparent;
}

/* 修改空状态下的输入框样式 */
.empty-state-content .input-wrapper {
  margin-top: 1.5rem;
  width: 100%;
}

/* 修改历史聊天列表样式 */
.chat-history {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.history-list {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.history-item {
  padding: 12px 16px;
  cursor: pointer;
  transition: all 0.2s ease;
  background-color: transparent;
  border-radius: 0;
}

.history-item:hover {
  background-color: #2d2d2d;
}

.history-item.active {
  background-color: #343541;
  border-left: none;
}

.history-content {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.history-title {
  color: #ececf1;
  font-size: 13px;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-time {
  color: #666;
  font-size: 12px;
}

/* Markdown 样式优化 */
:deep(.message-content) {
  color: #fff;
  font-size: 14px;
  line-height: 1.6;

  h1, h2, h3, h4, h5, h6 {
    color: #fff;
    margin: 1em 0;
  }

  p {
    color: #fff;
    margin: 0.5em 0;
  }

  a {
    text-decoration: none;
    transition: all 0.2s ease;
  }

  a:hover {
    text-decoration: underline;
    opacity: 0.8;
  }

  ul, ol {
    color: #fff;
    margin: 0.5em 0;
    padding-left: 2em;
  }

  li {
    margin: 0.25em 0;
  }

  blockquote {
    margin: 1em 0;
    padding: 1em;
    background: rgba(51, 51, 51, 0.6);
    border-left: 4px solid #4b4bff;
    border-radius: 4px;
    color: #666;
  }

  blockquote strong {
    color: #4b4bff;
  }
}

/* 修改展开按钮样式 */
.expand-btn {
  position: fixed;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  background: none;
  border: none;
  color: #666;
  padding: 8px;
  cursor: pointer;
  transition: all 0.2s;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
}

.expand-btn:hover {
  color: #fff;
}

/* 搜索结果样式 */
.search-result {
  background: rgba(75, 75, 255, 0.05);
  border: 1px solid rgba(75, 75, 255, 0.1);
  border-radius: 8px;
  padding: 16px;
  margin: 12px 0;
  transition: all 0.2s ease;
}

.search-result:hover {
  background: rgba(75, 75, 255, 0.1);
  border-color: rgba(75, 75, 255, 0.2);
}

.search-title {
  color: #4b4bff;
  font-size: 16px;
  font-weight: 500;
  text-decoration: none;
  display: block;
  margin-bottom: 8px;
  line-height: 1.4;
}

.search-title:hover {
  text-decoration: underline;
}

.search-snippet {
  color: #ccc;
  font-size: 14px;
  line-height: 1.6;
  margin-bottom: 8px;
}

.search-url {
  color: #666;
  font-size: 12px;
  word-break: break-all;
}

:deep(.message-content) {
  .search-result {
    background: rgba(75, 75, 255, 0.05);
    border: 1px solid rgba(75, 75, 255, 0.1);
    border-radius: 8px;
    padding: 16px;
    margin: 12px 0;
    transition: all 0.2s ease;
  }

  .search-result:hover {
    background: rgba(75, 75, 255, 0.1);
    border-color: rgba(75, 75, 255, 0.2);
  }

  .search-title {
    color: #4b4bff;
    font-size: 16px;
    font-weight: 500;
    text-decoration: none;
    display: block;
    margin-bottom: 8px;
    line-height: 1.4;
  }

  .search-title:hover {
    text-decoration: underline;
  }

  .search-snippet {
    color: #ccc;
    font-size: 14px;
    line-height: 1.6;
    margin-bottom: 8px;
  }

  .search-url {
    color: #666;
    font-size: 12px;
    word-break: break-all;
  }
}

/* 搜索面板样式 */
.search-panel {
  width: 320px;
  height: 100vh;
  background: #2d2d2d;
  border-right: 1px solid #333;
  display: flex;
  flex-direction: column;
}

.search-panel-header {
  padding: 16px;
  border-bottom: 1px solid #333;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.search-panel-header h3 {
  color: #fff;
  font-size: 16px;
  margin: 0;
}

.close-btn {
  background: none;
  border: none;
  color: #666;
  font-size: 20px;
  cursor: pointer;
  padding: 4px 8px;
}

.close-btn:hover {
  color: #fff;
}

.search-results-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.search-result-item {
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  margin-bottom: 8px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.search-result-item:hover {
  background: rgba(255, 255, 255, 0.05);
}

.search-result-item.active {
  background: rgba(75, 75, 255, 0.05);
  border-color: rgba(75, 75, 255, 0.2);
}

.result-header {
  cursor: pointer;
}

.result-source {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.source-name {
  color: #fff;
  font-size: 13px;
}

.result-date {
  color: #666;
  font-size: 12px;
  margin-left: auto;
}

.result-title {
  color: #fff;
  font-size: 14px;
  line-height: 1.4;
  margin-bottom: 4px;
}

.result-content {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  animation: slideDown 0.2s ease;
}

.result-snippet {
  color: #ccc;
  font-size: 13px;
  line-height: 1.6;
  margin-bottom: 8px;
}

.result-link {
  display: inline-block;
  color: #4b4bff;
  text-decoration: none;
  font-size: 13px;
  transition: all 0.2s ease;
}

.result-link:hover {
  text-decoration: underline;
}

/* 搜索结果详情面板 */
.result-detail-panel {
  flex: 1;
  height: 100vh;
  background: #1e1e1e;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.detail-header {
  padding: 16px;
  border-bottom: 1px solid #333;
  display: flex;
  align-items: center;
  gap: 16px;
}

.back-btn {
  background: none;
  border: none;
  color: #666;
  font-size: 20px;
  cursor: pointer;
  padding: 4px 8px;
}

.back-btn:hover {
  color: #fff;
}

.detail-header h3 {
  color: #fff;
  font-size: 18px;
  margin: 0;
  line-height: 1.4;
}

.detail-content {
  padding: 24px;
}

.detail-meta {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.detail-source {
  color: #fff;
  font-size: 14px;
}

.detail-date {
  color: #666;
  font-size: 14px;
}

.detail-text {
  color: #fff;
  font-size: 14px;
  line-height: 1.8;
  margin-bottom: 24px;
}

.detail-link {
  display: inline-block;
  color: #4b4bff;
  text-decoration: none;
  font-size: 14px;
  padding: 8px 16px;
  border: 1px solid #4b4bff;
  border-radius: 4px;
  transition: all 0.2s ease;
}

.detail-link:hover {
  background: rgba(75, 75, 255, 0.1);
}

/* 更新搜索加载状态样式 */
:deep(.search-loading-container) {
  background: rgba(75, 75, 255, 0.1);
  border: 1px solid rgba(75, 75, 255, 0.3);
  border-radius: 20px;
  padding: 0px 0px;
  margin: 12px 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  position: sticky;
  top: 0;
  z-index: 10;
  cursor: pointer;
  transition: all 0.2s ease;
  width: auto;
}

:deep(.search-loading-container:hover) {
  background: rgba(75, 75, 255, 0.2);
  border-color: rgba(75, 75, 255, 0.4);
  transform: translateY(-1px);
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

:deep(.search-loading-text) {
  color: #4b4bff;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
  padding: 4px 8px;
}

.thinking-process {
  background: rgba(75, 75, 255, 0.05);
  border: 1px solid rgba(75, 75, 255, 0.1);
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
}

.thinking-header {
  color: #4b4bff;
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 8px;
}

.thinking-content {
  color: #888;
  font-size: 14px;
  line-height: 1.6;
}

.response-content {
  color: #fff;
  font-size: 14px;
  line-height: 1.6;
}

/* 历史记录项内部布局 */
.history-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.history-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.history-actions {
  display: flex;
  gap: 8px;
  opacity: 0;
  transition: opacity 0.2s;
}

.history-item:hover .history-actions {
  opacity: 1;
}

.action-btn {
  background: none;
  border: none;
  color: #888;
  padding: 4px;
  cursor: pointer;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.action-btn:hover {
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
}

.action-btn:hover[title="删除"] {
  color: #ff4d4f;
  background: rgba(255, 77, 79, 0.1);
}

/* 弹窗通用样式 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  animation: fadeIn 0.2s ease;
}

.modal-content {
  background: #2d2d2d;
  border: 1px solid #444;
  border-radius: 16px;
  padding: 24px;
  width: 90%;
  max-width: 400px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4);
  animation: modalScale 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.modal-content h3 {
  color: #fff;
  margin-top: 0;
  margin-bottom: 16px;
  font-size: 18px;
}

.modal-content p {
  color: #aaa;
  margin-bottom: 24px;
  font-size: 14px;
  line-height: 1.5;
}

.modal-input {
  width: 100%;
  background: #3a3a3a;
  border: 1px solid #444;
  border-radius: 8px;
  padding: 10px 12px;
  color: #fff;
  font-size: 14px;
  margin-bottom: 24px;
  outline: none;
}

.modal-input:focus {
  border-color: #4b4bff;
}

.modal-buttons {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.btn-primary, .btn-danger, .btn-secondary {
  padding: 8px 16px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  border: none;
  transition: all 0.2s;
}

.btn-primary {
  background: #4b4bff;
  color: #fff;
}

.btn-primary:hover {
  background: #3a3aff;
}

.btn-danger {
  background: #ff4d4f;
  color: #fff;
}

.btn-danger:hover {
  background: #ff7875;
}

.btn-secondary {
  background: #444;
  color: #ccc;
}

.btn-secondary:hover {
  background: #555;
  color: #fff;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes modalScale {
  from { opacity: 0; transform: scale(0.9); }
  to { opacity: 1; transform: scale(1); }
}

/* 渐变遮罩效果 */
.chat-input-container::before {
  content: '';
  position: absolute;
  top: -40px;
  left: 0;
  right: 0;
  height: 40px;
  background: linear-gradient(to bottom, transparent, #1e1e1e);
  pointer-events: none;
  z-index: -1;
}

/* 在已有样式中添加 */
.file-info-container {
  margin-top: 12px;
  padding: 12px;
  background: rgba(75, 75, 255, 0.05);
  border: 1px solid rgba(75, 75, 255, 0.1);
  border-radius: 8px;
}

.file-info-header {
  color: #4b4bff;
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 8px;
}

.file-info-content {
  color: #fff;
  font-size: 14px;
  line-height: 1.6;
}

.file-info-content p {
  margin: 4px 0;
}

.search-loading-container.error {
  background: rgba(255, 75, 75, 0.1);
  border-color: rgba(255, 75, 75, 0.3);
}

.search-loading-container.error .search-loading-text {
  color: #ff4b4b;
}

/* 文件消息样式 */
:deep(.file-message) {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: rgba(75, 75, 255, 0.05);
  border: 1px solid rgba(75, 75, 255, 0.1);
  border-radius: 8px;
  margin: 8px 0;
}

:deep(.file-message.error) {
  background: rgba(255, 75, 75, 0.05);
  border-color: rgba(255, 75, 75, 0.1);
}

:deep(.file-icon) {
  font-size: 24px;
}

:deep(.file-info) {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

:deep(.file-name) {
  color: #fff;
  font-size: 14px;
  font-weight: 500;
}

:deep(.file-status) {
  color: #4b4bff;
  font-size: 12px;
}

:deep(.file-message.error .file-status) {
  color: #ff4b4b;
}

.upload-status-container {
  margin-bottom: 16px;
}

.upload-status {
  background: #2d2d2d;
  border-radius: 8px;
  overflow: hidden;
}

.upload-header {
  padding: 12px 16px;
  color: #fff;
  font-size: 14px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.upload-content {
  padding: 12px 16px;
}

.upload-file {
  display: flex;
  align-items: center;
  gap: 12px;
}

.file-icon {
  width: 32px;
  height: 32px;
}

.file-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.file-name {
  color: #fff;
  font-size: 14px;
  font-weight: 500;
}

.file-status {
  color: #888;
  font-size: 12px;
}

/* 文件上传消息样式 */
:deep(.cefa5c26) {
  background: #2d2d2d;
  border-radius: 6px;
  overflow: hidden;
  margin-bottom: 8px;
  box-shadow: 0 -4px 12px rgba(0, 0, 0, 0.1);
  width: 220px;
  z-index: 11;
  position: relative;  /* 将相对定位移到父容器 */
}

:deep(.ca114c67) {
  display: none;
}

:deep(.cd190a50) {
  display: flex;
  align-items: center;
  gap: 12px;
}

:deep(.d2d04dae) {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
}

:deep(.aea7ca45) {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

:deep(.f3a54b52) {
  color: #fff;
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 120px;  /* 减小文件名显示宽度 */
}

:deep(.ee357eab) {
  color: #888;
  font-size: 11px;
}

:deep(.error-message) {
  color: #ff4b4b;
  padding: 12px;
  background: rgba(255, 75, 75, 0.1);
  border: 1px solid rgba(255, 75, 75, 0.3);
  border-radius: 8px;
  margin: 8px 0;
}

:deep(.header-content) {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

:deep(.delete-btn) {
  background: none;
  border: none;
  color: #666;
  padding: 3px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  transition: all 0.2s;
  position: absolute;  /* 保持绝对定位 */
  top: 4px;
  right: 4px;
  z-index: 12;  /* 确保按钮始终在最上层 */
}

:deep(.delete-btn:hover) {
  color: #ff4b4b;
  background: rgba(255, 75, 75, 0.1);
}

:deep(.ds-icon) {
  svg {
    &[data-type="pdf"] path {
      fill: #F8CA27;
    }
    &[data-type="doc"] path, &[data-type="docx"] path {
      fill: #4B8BF4;
    }
    &[data-type="xls"] path, &[data-type="xlsx"] path {
      fill: #34A853;
    }
    &[data-type="ppt"] path, &[data-type="pptx"] path {
      fill: #EA4335;
    }
    &[data-type="txt"] path {
      fill: #9AA0A6;
    }
    &[data-type="image"] path {
      fill: #4B8BF4;
    }
  }
}

:deep(.ds-icon.b3a5d6c1) {
  font-size: 24px;  /* 减小图标大小 */
  width: 24px;
  height: 24px;
}

.logout-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: none;
  border: none;
  color: #666;
  cursor: pointer;
  transition: all 0.2s;
}

.logout-btn:hover {
  color: #ff4b4b;
}

.history-title {
  font-size: 14px;
  color: #fff;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 180px;  /* 限制宽度，防止标题太长 */
}

.history-time {
  font-size: 12px;
  color: #888;
}

.history-item {
  padding: 12px;
  cursor: pointer;
  transition: background-color 0.2s;
  border-radius: 6px;
  margin: 4px 0;
}

.history-item:hover {
  background-color: rgba(255, 255, 255, 0.1);
}

.history-item.active {
  background-color: rgba(75, 75, 255, 0.2);
}

.history-actions {
  display: flex;
  gap: 8px;
}

.action-btn {
  background: none;
  border: none;
  color: #666;
  cursor: pointer;
  transition: all 0.2s;
  border-radius: 4px;
}

.action-btn:hover {
  background: rgba(255, 255, 255, 0.1);
}

.rename-btn {
  display: flex;
  align-items: center;
  gap: 8px;
}

.delete-btn {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 对话框样式 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-content {
  background-color: #2d2d2d;
  border-radius: 8px;
  padding: 20px;
  width: 100%;
  max-width: 400px;
  box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
}

.app-container.light .modal-content {
  background-color: #ffffff;
  color: #333333;
}

.modal-content h3 {
  margin-bottom: 16px;
  font-size: 18px;
  font-weight: 500;
}

.modal-content p {
  margin-bottom: 20px;
  color: #aaa;
}

.app-container.light .modal-content p {
  color: #666;
}

.rename-input {
  width: 100%;
  padding: 10px;
  border: 1px solid #555;
  background-color: #333;
  color: #fff;
  border-radius: 4px;
  font-size: 14px;
  margin-bottom: 20px;
}

.app-container.light .rename-input {
  background-color: #f5f5f5;
  color: #333;
  border-color: #ddd;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

button.cancel-btn {
  background-color: transparent;
  border: 1px solid #555;
  color: #aaa;
  padding: 8px 16px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

button.cancel-btn:hover {
  background-color: rgba(255, 255, 255, 0.1);
}

button.confirm-btn {
  background-color: #0070f3;
  border: none;
  color: white;
  padding: 8px 16px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

button.confirm-btn:hover {
  background-color: #0051b3;
}

button.delete-btn {
  background-color: #e53e3e;
  border: none;
  color: white;
  padding: 8px 16px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

button.delete-btn:hover {
  background-color: #c53030;
}

.app-container.light button.cancel-btn {
  border-color: #ddd;
  color: #666;
}

.app-container.light button.cancel-btn:hover {
  background-color: rgba(0, 0, 0, 0.05);
}

/* 悬浮聊天按钮样式 */
.chat-float-button {
  position: fixed;
  right: 30px;
  bottom: 30px;
  width: 50px;
  height: 50px;
  border-radius: 50%;
  background-color: #4b4bff;
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  z-index: 1000;
  transition: all 0.3s ease;
}

.chat-float-button:hover {
  transform: scale(1.05);
  box-shadow: 0 6px 12px rgba(0, 0, 0, 0.3);
}

/* 聊天弹窗样式 */
.chat-popup {
  position: fixed;
  right: 30px;
  bottom: 30px;
  width: 320px;
  height: 400px;
  background-color: #2d2d2d;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
  display: flex;
  flex-direction: column;
  z-index: 1000;
  overflow: hidden;
  animation: popupFadeIn 0.3s ease;
}

.app-container.light .chat-popup {
  background-color: #ffffff;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
}

@keyframes popupFadeIn {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.chat-popup-header {
  padding: 12px 16px;
  border-bottom: 1px solid #333;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.app-container.light .chat-popup-header {
  border-bottom-color: #e0e0e0;
}

.chat-popup-header h3 {
  color: #fff;
  font-size: 16px;
  margin: 0;
}

.app-container.light .chat-popup-header h3 {
  color: #333;
}

.chat-popup-close {
  background: none;
  border: none;
  color: #666;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.chat-popup-close:hover {
  color: #fff;
  background: rgba(255, 255, 255, 0.1);
}

.app-container.light .chat-popup-close:hover {
  color: #333;
  background: rgba(0, 0, 0, 0.05);
}

.chat-popup-messages {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.popup-message {
  max-width: 80%;
  padding: 8px 12px;
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.4;
}

.popup-user-message {
  align-self: flex-end;
  background-color: #4b4bff;
  color: white;
  border-bottom-right-radius: 4px;
}

.popup-assistant-message {
  align-self: flex-start;
  background-color: #3a3a3a;
  color: white;
  border-bottom-left-radius: 4px;
}

.app-container.light .popup-assistant-message {
  background-color: #f0f0f0;
  color: #333;
}

.chat-popup-input {
  padding: 12px;
  border-top: 1px solid #333;
  display: flex;
  gap: 8px;
}

.app-container.light .chat-popup-input {
  border-top-color: #e0e0e0;
}

.chat-popup-input input {
  flex: 1;
  background-color: #3a3a3a;
  border: none;
  color: white;
  padding: 8px 12px;
  border-radius: 20px;
  font-size: 14px;
  outline: none;
}

.app-container.light .chat-popup-input input {
  background-color: #f0f0f0;
  color: #333;
}

.chat-popup-input input::placeholder {
  color: #999;
}

.popup-send-btn {
  background-color: #4b4bff;
  border: none;
  color: white;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.2s;
}

.popup-send-btn:hover {
  background-color: #3a3aff;
}

.popup-send-btn:disabled {
  background-color: #555;
  cursor: not-allowed;
}

/* 在 popup-message 样式下添加加载状态样式 */
.popup-message.popup-assistant-message:has(.loading-dots) {
  background-color: #4b4bff20;
}

.loading-dots {
  display: inline-flex;
  align-items: center;
}

.loading-dots span {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: currentColor;
  margin: 0 2px;
  animation: loadingDots 1.4s infinite ease-in-out both;
}

.loading-dots span:nth-child(1) {
  animation-delay: -0.32s;
}

.loading-dots span:nth-child(2) {
  animation-delay: -0.16s;
}

@keyframes loadingDots {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1); }
}

/* 思考中打点动画 */
.thinking-spinner {
  display: flex;
  gap: 4px;
  padding: 8px 12px;
  background: rgba(75, 75, 255, 0.1);
  border-radius: 12px;
  width: fit-content;
  align-items: center;
}

.thinking-spinner .dot {
  width: 6px;
  height: 6px;
  background-color: #4b4bff;
  border-radius: 50%;
  animation: pulse 1.4s infinite ease-in-out both;
}

.thinking-spinner .dot:nth-child(1) { animation-delay: -0.32s; }
.thinking-spinner .dot:nth-child(2) { animation-delay: -0.16s; }

@keyframes pulse {
  0%, 80%, 100% { transform: scale(0); opacity: 0.3; }
  40% { transform: scale(1.0); opacity: 1; }
}

/* 电商客服按钮样式 */
.ecommerce-btn {
  background-color: #ff4d4f !important;
  color: white !important;
  transition: all 0.3s ease;
}

.ecommerce-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.ecommerce-link {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  background: linear-gradient(135deg, #ff4d4f 0%, #ff7875 60%, #ff9c9d 100%);
  border-radius: 12px;
  cursor: pointer;
  margin-bottom: 16px;
  transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
  box-shadow: 0 4px 12px rgba(255, 77, 79, 0.3);
  position: relative;
  overflow: hidden;
}

.ecommerce-link:before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: linear-gradient(45deg, rgba(255, 255, 255, 0.1) 0%, rgba(255, 255, 255, 0) 70%);
  z-index: 1;
}

.ecommerce-link:hover {
  transform: translateY(-4px) scale(1.02);
  box-shadow: 0 8px 16px rgba(255, 77, 79, 0.4);
}

.ecommerce-link:active {
  transform: translateY(0) scale(0.98);
  box-shadow: 0 2px 8px rgba(255, 77, 79, 0.3);
}

.ecommerce-icon {
  width: 28px;
  height: 28px;
  margin-right: 12px;
  position: relative;
  z-index: 2;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.1));
}

.ecommerce-text {
  color: white;
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.5px;
  position: relative;
  z-index: 2;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
}

.ecommerce-badge {
  position: absolute;
  top: -6px;
  right: -6px;
  background-color: #ffeb3b;
  color: #d32f2f;
  font-size: 12px;
  font-weight: bold;
  padding: 2px 6px;
  border-radius: 10px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
  z-index: 3;
  transform: rotate(15deg);
}

/* 思考过程样式 */
:deep(.message-wrapper) {
  display: flex;
  flex-direction: column;
  gap: 16px;
  width: 100%;
}

:deep(.thinking-process) {
  background: rgba(75, 75, 255, 0.05);
  border-radius: 8px;
  padding: 2px;
  margin-bottom: 16px;
  position: relative;
}

:deep(.thinking-content) {
  font-size: 14px;
  line-height: 1.6;
  overflow: auto;
  padding: 0;
}

:deep(.thinking-content blockquote) {
  margin: 0;
  padding: 16px;
  background: rgba(51, 51, 51, 0.4);
  border-left: 4px solid #4b4bff;
  border-radius: 0 8px 8px 0;
  color: #e0e0e0;
}

:deep(.thinking-content strong) {
  color: #4b4bff;
  font-weight: 600;
  display: block;
  margin-bottom: 8px;
}

:deep(.thinking-content p) {
  margin: 8px 0;
  color: #e0e0e0;
}

:deep(.thinking-content code) {
  background: rgba(75, 75, 255, 0.1);
  padding: 2px 4px;
  border-radius: 4px;
  color: #e0e0e0;
  font-family: monospace;
}

:deep(.thinking-content pre) {
  background: rgba(51, 51, 51, 0.6);
  padding: 12px;
  border-radius: 4px;
  overflow-x: auto;
  margin: 10px 0;
}

:deep(.thinking-content pre code) {
  background: transparent;
  padding: 0;
}

:deep(.message-text) {
  font-size: 14px;
  line-height: 1.6;
}
</style>