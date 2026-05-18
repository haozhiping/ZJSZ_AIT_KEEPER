import { defineStore } from 'pinia'
import { ref } from 'vue'
import { ApiService, type Conversation, type Message } from '../services/api'

export const useConversationStore = defineStore('conversation', () => {
  // --- 状态变量 (State) ---
  // 当前正在进行的会话 ID，如果是新会话则为 null
  const currentConversationId = ref<number | null>(null)
  // 标识当前是否为全新开启的会话（还未产生第一条消息）
  const isNewConversation = ref(true)
  // 侧边栏显示的会话历史记录列表
  const conversations = ref<Conversation[]>([])
  // 当前窗口展示的消息流（包括用户提问和 AI 回复）
  const currentMessages = ref<Message[]>([])

  // --- 动作 (Actions) ---

  /**
   * 【创建新会话】：在数据库中预分配一个 ID，并同步刷新侧边栏列表。
   * 这样可以实时在左侧看到“新对话”的条目。
   */
  const createNewConversation = async () => {
    try {
      currentConversationId.value = await ApiService.createConversation()
      isNewConversation.value = false
      // 刷新侧边栏，让用户立即看到新生成的会话
      await loadUserConversations()
      return currentConversationId.value
    } catch (error) {
      console.error('创建会话失败:', error)
      throw error
    }
  }

  /**
   * 【获取会话列表】：从后端拉取当前用户的所有历史聊天记录。
   * 用于侧边栏的展示。
   */
  const loadUserConversations = async () => {
    try {
      const userId = localStorage.getItem('user_id')
      if (!userId) throw new Error('未找到用户 ID')
      conversations.value = await ApiService.getUserConversations(userId)
    } catch (error) {
      console.error('加载会话列表失败:', error)
      throw error
    }
  }

  /**
   * 【切换/加载消息】：点击左侧历史记录时调用，加载对应 ID 的所有对话详情。
   */
  const loadConversationMessages = async (conversationId: number) => {
    try {
      currentConversationId.value = conversationId
      isNewConversation.value = false
      currentMessages.value = await ApiService.getConversationMessages(conversationId)
    } catch (error) {
      console.error('加载消息详情失败:', error)
      throw error
    }
  }

  /**
   * 【重置状态】：点击“开启新对话”按钮时，清空当前窗口，恢复初始化状态。
   */
  const resetConversation = () => {
    currentConversationId.value = null
    isNewConversation.value = true
    currentMessages.value = []
  }

  /**
   * 【删除会话】：从后端移除记录，如果删除的是当前正在看的，则重置主窗口。
   */
  const deleteConversation = async (conversationId: number) => {
    try {
      await ApiService.deleteConversation(conversationId)
      if (currentConversationId.value === conversationId) {
        resetConversation()
      }
      await loadUserConversations()
    } catch (error) {
      console.error('删除会话失败:', error)
      throw error
    }
  }

  /**
   * 【重命名】：修改会话标题。
   */
  const updateConversationName = async (conversationId: number, name: string) => {
    try {
      await ApiService.updateConversationName(conversationId, name)
      await loadUserConversations()
    } catch (error) {
      console.error('更新标题失败:', error)
      throw error
    }
  }

  return {
    currentConversationId,
    isNewConversation,
    conversations,
    currentMessages,
    createNewConversation,
    loadUserConversations,
    loadConversationMessages,
    resetConversation,
    deleteConversation,
    updateConversationName
  }
}) 