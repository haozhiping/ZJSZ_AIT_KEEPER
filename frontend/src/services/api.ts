import { ChatMessage } from '../types'
import axios from './axios'
import router from '../router'
import { sha256 } from '../utils/crypto'

// 接口定义
interface StreamChunk {
  type?: 'think' | 'response' | 'search_results'
  content: string
  searchResults?: any[]
}

export interface UserCreate {
  username: string
  email: string
  password: string
}

export interface UserLogin {
  email: string
  password: string
}

export interface Token {
  access_token: string
  token_type: string
}

export interface Conversation {
  id: number
  created_at: string
  title: string
  status: 'ongoing' | 'completed'
  dialogue_type: string
}

export interface Message {
  id: number
  conversation_id: number
  sender: 'user' | 'assistant'
  content: string
  created_at: string
  message_type: string
}

export class ApiService {
  private static baseUrl = import.meta.env.VITE_API_BASE_URL

  /**
   * 【核心流处理】：解析后端返回的 SSE (Server-Sent Events) 数据流。
   */
  static async handleChatStream(reader: ReadableStreamDefaultReader<Uint8Array>, 
                               onChunk: (chunk: StreamChunk) => void) {
    const decoder = new TextDecoder()
    let thinkContent = ''
    let responseContent = ''
    let isInThinkingMode = false
    
    try {
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        
        const text = decoder.decode(value)
        const lines = text.split('\n')
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const dataStr = line.slice(6).trim()
            if (dataStr === '[DONE]') continue
            
            try {
              // 尝试解析为 JSON（用于处理状态消息或结构化输出）
              const parsed = JSON.parse(dataStr)
              if (parsed.type === 'status') {
                // 暂时忽略状态消息，或者将来可以回调给前端显示进度
                console.log(`[Agent Status] ${parsed.msg}`)
                continue
              }
              if (parsed.type === 'search_start') {
                // 【新增】：忽略握手协议信号，防止其直接打印在聊天屏幕上
                continue
              }
              if (parsed.type === 'search_results') {
                // 【新增】：通用流处理器捕获搜索结果
                onChunk({ type: 'search_results', content: '', searchResults: parsed.results })
                continue
              }
              // 如果是普通字符串内容，解析后继续处理
              const content = typeof parsed === 'string' ? parsed : JSON.stringify(parsed)
              processContent(content)
            } catch {
              // 如果解析 JSON 失败，说明是原始字符串流
              processContent(dataStr)
            }
          }
        }

        function processContent(content: string) {
          let processStr = content
            .replace(/^"|"$/g, '') 
            .replace(/\\"/g, '"')  
            .replace(/\\n/g, '\n'); 
          
          if (processStr.includes('<think>')) {
            isInThinkingMode = true;
            processStr = processStr.split('<think>')[1] || '';
          }
          if (processStr.includes('</think>')) {
            isInThinkingMode = false;
            const parts = processStr.split('</think>');
            thinkContent += parts[0];
            onChunk({ type: 'think', content: thinkContent });
            processStr = parts[1] || '';
          }

          if (isInThinkingMode) {
            thinkContent += processStr;
            onChunk({ type: 'think', content: thinkContent });
          } else if (processStr) {
            responseContent += processStr;
            onChunk({ type: 'response', content: responseContent });
          }
        }
      }
    } catch (error) {
      console.error('读取流出错:', error)
      throw error
    }
  }

  /** 创建新会话 */
  static async createConversation(): Promise<number> {
    const response = await fetch(`${this.baseUrl}/api/conversations`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      },
      body: JSON.stringify({
        user_id: localStorage.getItem('user_id')
      })
    })
    const data = await response.json()
    return data.conversation_id
  }

  /** 获取所有会话列表 */
  static async getUserConversations(): Promise<Conversation[]> {
    const response = await axios.get('/api/conversations')
    return response.data
  }

  /** 获取单场对话的历史记录 */
  static async getConversationMessages(conversationId: number): Promise<Message[]> {
    const response = await axios.get(`/api/conversations/${conversationId}/history`)
    return response.data
  }

  /** 删除会话 */
  static async deleteConversation(id: number) {
    await axios.delete(`/api/conversations/${id}`)
  }

  /** 重命名会话 */
  static async updateConversationName(id: number, title: string) {
    await axios.put(`/api/conversations/${id}`, { title })
  }

  /** 【终极版】：发送支持多模式叠加的统一对话请求 */
  static async chatUniversal(
    messages: any[], 
    conversationId: number, 
    options: { webSearch: boolean, deepThinking: boolean, taskId?: string, scene?: string, images?: string[] }
): Promise<ReadableStreamDefaultReader<Uint8Array>> {
    const formData = new URLSearchParams({
      query: messages[messages.length - 1].content,
      session_id: conversationId.toString(),
      is_stream: 'true',
      scene: options.scene || 'general',
      web_search: options.webSearch ? 'true' : 'false',
      deep_thinking: options.deepThinking ? 'true' : 'false'
    })

    if (options.images && options.images.length > 0) {
      formData.append('images', JSON.stringify(options.images))
    }
    
    if (options.taskId) {
      formData.append('task_id', options.taskId)
    }

    const response = await fetch(`${this.baseUrl}/api/v1/chat/query`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      },
      body: formData
    })
    if (!response.ok) throw new Error('Universal request failed')
    return response.body!.getReader()
  }

  /** 发送普通聊天消息 (支持图片) */
  static async chat(messages: any[], conversationId: number, taskId?: string, scene: string = 'general', images?: string[]): Promise<ReadableStreamDefaultReader<Uint8Array>> {
    const lastContent = messages.length > 0 ? messages[messages.length - 1].content : ''
    const formData = new URLSearchParams({
      query: lastContent,
      session_id: conversationId.toString(),
      is_stream: 'true',
      scene: scene
    })
    if (images && images.length > 0) {
      formData.append('images', JSON.stringify(images))
    }
    if (taskId) {
      formData.append('task_id', taskId)
    }
    const response = await fetch(`${this.baseUrl}/api/v1/chat/query`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      },
      body: formData
    })
    if (!response.ok) throw new Error('Chat request failed')
    return response.body!.getReader()
  }

  /** 发送深度思考请求 (支持图片) */
  static async reason(messages: any[], conversationId: number, taskId?: string, scene: string = 'general', images?: string[]): Promise<ReadableStreamDefaultReader<Uint8Array>> {
    const lastContent = messages.length > 0 ? messages[messages.length - 1].content : ''
    const formData = new URLSearchParams({
      query: lastContent,
      session_id: conversationId.toString(),
      is_stream: 'true',
      mode: 'reasoning',
      scene: scene
    })
    if (images && images.length > 0) {
      formData.append('images', JSON.stringify(images))
    }
    if (taskId) {
      formData.append('task_id', taskId)
    }

    const response = await fetch(`${this.baseUrl}/api/v1/chat/query`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      },
      body: formData
    })
    if (!response.ok) throw new Error('Reasoning request failed')
    return response.body!.getReader()
  }

  /** 发送联网搜索请求 (支持图片) */
  static async search(messages: any[], conversationId: number, taskId?: string, scene: string = 'general', images?: string[]): Promise<ReadableStreamDefaultReader<Uint8Array>> {
    const lastContent = messages.length > 0 ? messages[messages.length - 1].content : ''
    const formData = new URLSearchParams({
      query: lastContent,
      session_id: conversationId.toString(),
      is_stream: 'true',
      mode: 'search',
      scene: scene
    })
    if (images && images.length > 0) {
      formData.append('images', JSON.stringify(images))
    }
    if (taskId) {
      formData.append('task_id', taskId)
    }

    const response = await fetch(`${this.baseUrl}/api/v1/chat/query`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      },
      body: formData
    })
    if (!response.ok) throw new Error('Search request failed')
    return response.body!.getReader()
  }

  /** 获取所有场景配置 */
  static async getScenes(): Promise<any[]> {
    const response = await fetch(`${this.baseUrl}/api/v1/system/scenes`, {
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      }
    })
    const result = await response.json()
    return result.data || []
  }
}

export const AuthService = {
  /** 用户注册 */
  async register(data: UserCreate): Promise<Token> {
    const hashedPassword = await sha256(data.password)
    const response = await axios.post('/api/register', {
      username: data.username,
      email: data.email,
      password: hashedPassword
    })
    return response.data
  },

  /** 用户登录 */
  async login(data: UserLogin): Promise<Token> {
    const hashedPassword = await sha256(data.password)
    const response = await axios.post('/api/token', {
      email: data.email,
      password: hashedPassword
    }, {
      headers: {
        'Content-Type': 'application/json'
      }
    })
    return response.data
  },

  /** 退出登录 */
  async logout() {
    localStorage.removeItem('token')
    localStorage.removeItem('user_id')
    router.push('/login')
  },

  /** 验证 Token */
  async validateToken() {
    try {
      await axios.get('/api/validate-token')
      return true
    } catch {
      return false
    }
  },

  /** 获取用户信息 */
  async getUserInfo() {
    const response = await axios.get('/api/users/me')
    return response.data
  }
}