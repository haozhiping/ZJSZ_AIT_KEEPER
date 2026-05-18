<template>
  <div class="kb-container">
    <!-- 顶部导航 -->
    <header class="kb-header">
      <div class="header-left">
        <button class="back-btn" @click="goBack">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>
        </button>
        <h1 class="header-title">知识库管理</h1>
        <span class="header-badge">{{ documents.length }} 个文档</span>
      </div>
      <div class="header-right">
        <input type="file" ref="fileInput" @change="handleFileUpload" accept=".pdf,.xlsx,.xls,.csv,.md,.txt,.doc,.docx" style="display:none" multiple />
      </div>
    </header>

    <!-- 常驻上传区 (高级感设计) -->
    <section class="upload-section">
      <div class="quick-upload-card" 
           @dragover.prevent="isDragging = true"
           @dragleave="isDragging = false"
           @drop.prevent="handleDrop"
           :class="{ 'dragging': isDragging }"
           @click="triggerUpload">
        <div class="glass-content">
          <div class="upload-icon-wrapper">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="url(#uploadGradient)" stroke-width="2.5">
              <defs>
                <linearGradient id="uploadGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" style="stop-color:#818cf8"></stop>
                  <stop offset="100%" style="stop-color:#c084fc"></stop>
                </linearGradient>
              </defs>
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
              <polyline points="17 8 12 3 7 8"></polyline>
              <line x1="12" y1="3" x2="12" y2="15"></line>
            </svg>
          </div>
          <div class="upload-text">
            <h3>快速投喂知识库</h3>
            <p>支持多选 PDF, Word, Excel, MD, TXT，拖入或点击即可</p>
          </div>
          <!-- 【场景选择器】 -->
          <div class="category-picker" @click.stop>
            <span class="picker-label">存入场景：</span>
            <select v-model="selectedCategory" class="custom-select">
              <option v-for="scene in scenes" :key="scene.id" :value="scene.id">
                {{ scene.icon }} {{ scene.name }}
              </option>
            </select>
          </div>
          <button class="upload-action-btn">选择文件</button>
        </div>
      </div>

      <!-- 上传中状态栏 -->
      <div class="upload-progress-area" v-if="uploadingFiles.length > 0">
        <div class="upload-pill" v-for="(f, i) in uploadingFiles" :key="i" :class="{ 'has-error': f.status.includes('失败') }">
          <span class="upload-name">{{ f.name }}</span>
          <div class="mini-progress" v-if="!f.status.includes('失败')"><div class="fill" :style="{ width: f.progress + '%' }"></div></div>
          <span class="upload-status-text" :class="{ 'error-text': f.status.includes('失败') }" :title="f.errorMsg">{{ f.status }}</span>
          <button v-if="f.status.includes('失败')" class="remove-upload-btn" @click="removeUploadingFile(i)" title="移除">✖</button>
        </div>
      </div>
    </section>

    <!-- 文档列表区 (独立滚动) -->
    <section class="list-section">
      <div class="section-header">
        <h2 class="section-title">已上传文档</h2>
        <div class="refresh-indicator" v-if="fetchInterval">
          <div class="dot-flashing"></div>
          正在自动同步状态...
        </div>
      </div>

      <!-- 【新增】：场景筛选器 (文件夹风格) -->
      <div class="filter-bar">
        <button 
          class="filter-tab" 
          :class="{ active: filterCategory === 'all' }"
          @click="filterCategory = 'all'"
        >
          <span class="tab-icon">📂</span>
          全部文档
        </button>
        <button 
          v-for="scene in scenes" 
          :key="scene.id"
          class="filter-tab"
          :class="{ active: filterCategory === scene.id }"
          @click="filterCategory = scene.id"
        >
          <span class="tab-icon">{{ scene.icon }}</span>
          {{ scene.name }}
        </button>
      </div>

      <div class="doc-grid" v-if="filteredDocuments.length > 0">
          <div class="doc-card" v-for="doc in filteredDocuments" :key="doc.id" @click="viewChunks(doc)">
            <div class="doc-icon" :class="'type-' + doc.file_type">
              {{ getTypeIcon(doc.file_type) }}
            </div>
            <div class="doc-info">
              <h4 class="doc-name" :title="doc.filename">{{ doc.filename }}</h4>
              <div class="doc-meta">
                <span class="doc-size">{{ formatSize(doc.file_size) }}</span>
                <span class="doc-date">{{ formatDate(doc.created_at) }}</span>
                <span v-if="doc.chunk_count" class="doc-chunk-badge">
                  🧩 {{ doc.chunk_count }} 块
                </span>
              </div>
              <div class="doc-status-group">
                <div style="display: flex; align-items: center; gap: 8px;">
                  <div class="doc-status" :class="'status-' + doc.status">
                    {{ getStatusText(doc.status) }}
                  </div>
                  <div v-if="(doc.status === 'processing' || doc.status === 'uploading') && doc.running_tasks && doc.running_tasks.length > 0" class="doc-running-task">
                    <div class="spinner-mini"></div>
                    {{ doc.running_tasks.join(', ') }}...
                  </div>
                </div>
                <!-- 显示分类标签 -->
                <div class="doc-category-tag" :class="doc.category">
                  {{ getCategoryLabel(doc.category) }}
                </div>
                <div v-if="doc.status === 'failed' && doc.error_msg" class="doc-error-msg" :title="doc.error_msg">
                  {{ doc.error_msg }}
                </div>
              </div>
            </div>
            <button class="doc-delete" @click.stop="deleteDocument(doc.id)" title="删除">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
          </div>
      </div>

      <div class="empty-state" v-else>
        <div class="empty-icon">📂</div>
        <p>{{ filterCategory === 'all' ? '暂无文档，请从上方上传' : '该场景下暂无文档' }}</p>
      </div>
    </section>

    <!-- 【新增】：切块详情对话框 -->
    <div v-if="showChunksModal" class="modal-overlay" @click="showChunksModal = false">
      <div class="modal-content" @click.stop>
        <div class="modal-header">
          <h3>文档切块详情 - {{ selectedDoc?.original_name || selectedDoc?.filename }}</h3>
          <button class="close-btn" @click="showChunksModal = false">✖</button>
        </div>
        <div class="modal-body" v-if="isLoadingChunks">
          <div class="loading-spinner"></div>
          正在加载向量块...
        </div>
        <div class="modal-body" v-else>
          <div class="chunk-list">
            <div v-for="chunk in docChunks" :key="chunk.id" class="chunk-item">
              <div class="chunk-tag">#{{ chunk.part || 0 }}</div>
              <div class="chunk-title" v-if="chunk.title">{{ chunk.title }}</div>
              <div class="chunk-text">{{ chunk.content }}</div>
            </div>
            <div v-if="docChunks.length === 0" class="empty-chunks">
              暂无切块数据，请确保文档已解析完成。
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from '../services/axios'
import { ApiService } from '../services/api'

const router = useRouter()
const fileInput = ref<HTMLInputElement | null>(null)
const documents = ref<any[]>([])
const uploadingFiles = ref<any[]>([])
const isDragging = ref(false)
const selectedCategory = ref('general')
const filterCategory = ref('all') // 【新增】：当前筛选分类
const scenes = ref<any[]>([])
const showChunksModal = ref(false)
const selectedDoc = ref<any>(null)
const docChunks = ref<any[]>([])
const isLoadingChunks = ref(false)

// 【新增】：根据筛选条件过滤文档列表
const filteredDocuments = computed(() => {
  if (filterCategory.value === 'all') return documents.value
  return documents.value.filter(doc => doc.category === filterCategory.value)
})

const goBack = () => router.push('/')
const triggerUpload = () => fileInput.value?.click()

const fetchDocuments = async () => {
  try {
    const res = await axios.get('/api/knowledge/documents')
    // 按创建时间倒序排列
    documents.value = res.data.sort((a: any, b: any) => 
      new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
    )
    
    // 检查是否需要开启轮询
    const hasProcessing = documents.value.some(d => d.status === 'processing' || d.status === 'uploading')
    if (hasProcessing) {
      startPolling()
    }
  } catch (e) {
    console.error('获取文档列表失败:', e)
  }
}

const fetchScenes = async () => {
  try {
    scenes.value = await ApiService.getScenes()
  } catch (e) {
    console.error('获取场景列表失败:', e)
  }
}

const handleFileUpload = async (e: Event) => {
  const files = (e.target as HTMLInputElement).files
  if (!files) return
  for (const file of Array.from(files)) {
    await uploadFile(file)
  }
  if (fileInput.value) fileInput.value.value = ''
}

const handleDrop = async (e: DragEvent) => {
  isDragging.value = false
  const files = e.dataTransfer?.files
  if (!files) return
  for (const file of Array.from(files)) {
    await uploadFile(file)
  }
}

const removeUploadingFile = (index: number) => {
  uploadingFiles.value.splice(index, 1)
}

const uploadFile = async (file: File) => {
  const item: any = { name: file.name, progress: 0, status: '上传中...', errorMsg: '' }
  uploadingFiles.value.push(item)
  
  try {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('category', selectedCategory.value) // 【新增】：发送分类
    
    await axios.post('/api/knowledge/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e: any) => {
        item.progress = Math.round((e.loaded * 100) / e.total)
      }
    })
    item.status = '解析中...'
    item.progress = 100
    
    // 刷新列表
    await fetchDocuments()
    
    // 延迟移除上传项
    setTimeout(() => {
      const idx = uploadingFiles.value.indexOf(item)
      if (idx > -1) uploadingFiles.value.splice(idx, 1)
    }, 2000)
  } catch (e: any) {
    item.status = '上传失败'
    item.errorMsg = e.response?.data?.detail || e.message || '未知错误'
    console.error('上传失败:', e)
  }
}

const fetchInterval = ref<any>(null)

const startPolling = () => {
  if (fetchInterval.value) return
  fetchInterval.value = setInterval(async () => {
    await fetchDocuments()
    // 如果没有正在处理的文档了，停止轮询
    const hasProcessing = documents.value.some(d => d.status === 'processing' || d.status === 'uploading')
    if (!hasProcessing) {
      stopPolling()
    }
  }, 5000)
}

const stopPolling = () => {
  if (fetchInterval.value) {
    clearInterval(fetchInterval.value)
    fetchInterval.value = null
  }
}

const deleteDocument = async (id: number) => {
  if (!confirm('确定删除此文档？')) return
  try {
    await axios.delete(`/api/knowledge/documents/${id}`)
    documents.value = documents.value.filter(d => d.id !== id)
  } catch (e) {
    console.error('删除失败:', e)
  }
}

const getTypeIcon = (type: string) => {
  const icons: Record<string, string> = { pdf: '📕', excel: '📗', markdown: '📘', text: '📄' }
  return icons[type] || '📁'
}

const getStatusText = (status: string) => {
  const map: Record<string, string> = {
    uploading: '上传中', processing: '解析中', completed: '已完成', failed: '解析失败'
  }
  return map[status] || status
}

const getCategoryLabel = (cat: string) => {
  const scene = scenes.value.find(s => s.id === cat)
  if (scene) return `${scene.icon} ${scene.name.slice(0, 2)}`
  return cat === 'general' ? '🌍 通用' : cat
}

const formatSize = (bytes: number) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i]
}

const formatDate = (iso: string) => {
  if (!iso) return ''
  const d = new Date(iso)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

const viewChunks = async (doc: any) => {
  if (doc.status !== 'completed') return
  selectedDoc.value = doc
  showChunksModal.value = true
  isLoadingChunks.value = true
  docChunks.value = []
  
  try {
    const res = await axios.get(`/api/knowledge/documents/${doc.id}/chunks`)
    docChunks.value = res.data.chunks || []
  } catch (e) {
    console.error('获取切块失败:', e)
  } finally {
    isLoadingChunks.value = false
  }
}

onMounted(async () => {
  await fetchScenes()
  await fetchDocuments()
})
onUnmounted(stopPolling)
</script>

<style scoped>
<style scoped>
.kb-container {
  height: 100vh;
  background: radial-gradient(circle at top right, #1e1b4b, #020617);
  background-color: #020617;
  color: #f8fafc;
  display: flex;
  flex-direction: column;
  padding: 0;
  font-family: 'Outfit', 'Inter', sans-serif;
  overflow: hidden;
}

.kb-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px 48px;
  background: rgba(2, 6, 23, 0.7);
  backdrop-filter: blur(20px);
  border-bottom: 1px solid rgba(255,255,255,0.05);
  z-index: 10;
}

.header-left { display: flex; align-items: center; gap: 20px; }

.back-btn {
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.1);
  border-radius: 12px;
  color: #94a3b8;
  width: 44px; height: 44px;
  display: flex; align-items: center; justify-content: center;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
.back-btn:hover { 
  background: rgba(99,102,241,0.1); 
  border-color: #6366f1; 
  color: #fff;
  transform: translateX(-3px);
}

.header-title {
  font-size: 28px; font-weight: 800; margin: 0;
  background: linear-gradient(135deg, #a5b4fc, #e879f9);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  letter-spacing: -0.5px;
}

.header-badge {
  background: rgba(99,102,241,0.1);
  border: 1px solid rgba(99,102,241,0.2);
  color: #818cf8;
  padding: 4px 14px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 600;
}

.upload-btn {
  display: flex; align-items: center; gap: 8px;
  background: linear-gradient(135deg, #6366f1, #a855f7);
  color: #fff; border: none;
  padding: 12px 24px;
  border-radius: 14px;
  font-size: 14px; font-weight: 700;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 4px 20px rgba(99,102,241,0.4);
}
.upload-btn:hover { 
  transform: translateY(-2px); 
  box-shadow: 0 8px 25px rgba(168,85,247,0.5); 
}

/* Upload Section */
.upload-section {
  padding: 24px 48px;
  background: linear-gradient(to bottom, rgba(2,6,23,0.3), transparent);
  flex-shrink: 0;
}

.quick-upload-card {
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 20px;
  padding: 24px;
  cursor: pointer;
  transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
}
.quick-upload-card::before {
  content: ''; position: absolute; top: 0; left: 0; width: 100%; height: 100%;
  background: linear-gradient(45deg, transparent, rgba(99,102,241,0.05), transparent);
  transform: translateX(-100%); transition: 0.6s;
}
.quick-upload-card:hover::before { transform: translateX(100%); }

.quick-upload-card:hover, .quick-upload-card.dragging {
  border-color: rgba(99,102,241,0.5);
  background: rgba(255,255,255,0.05);
  box-shadow: 0 0 40px rgba(99,102,241,0.15);
  transform: translateY(-2px);
}

.glass-content {
  display: flex;
  align-items: center;
  gap: 24px;
}

.upload-icon-wrapper {
  width: 56px; height: 56px;
  background: rgba(99,102,241,0.1);
  border-radius: 16px;
  display: flex; align-items: center; justify-content: center;
  box-shadow: inset 0 0 20px rgba(99,102,241,0.1);
}

.upload-text h3 { margin: 0 0 6px; font-size: 18px; font-weight: 700; color: #fff; }
.upload-text p { margin: 0; font-size: 14px; color: #94a3b8; }

.upload-action-btn {
  margin-left: auto;
  background: linear-gradient(135deg, #6366f1, #a855f7);
  color: #fff;
  border: none;
  padding: 12px 24px;
  border-radius: 14px;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);
}
.upload-action-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(168, 85, 247, 0.4);
}

.upload-progress-area {
  margin-top: 20px;
  display: flex; flex-wrap: wrap; gap: 12px;
}
.upload-pill {
  background: rgba(99,102,241,0.08);
  border: 1px solid rgba(99,102,241,0.15);
  border-radius: 30px;
  padding: 8px 16px;
  display: flex; align-items: center; gap: 12px;
  animation: fadeIn 0.3s ease-out;
}
.upload-name { font-size: 12px; font-weight: 600; color: #475569; max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mini-progress { width: 40px; height: 3px; background: rgba(255,255,255,0.1); border-radius: 2px; }
.fill { height: 100%; background: #6366f1; border-radius: 2px; }
.upload-status-text { font-size: 11px; color: #818cf8; font-weight: 600; cursor: default; }

.upload-pill.has-error {
  border-color: rgba(239, 68, 68, 0.4);
  background: rgba(239, 68, 68, 0.1);
}
.error-text {
  color: #f87171 !important;
}
.remove-upload-btn {
  background: none;
  border: none;
  color: #f87171;
  cursor: pointer;
  font-size: 12px;
  margin-left: 4px;
  padding: 0;
  display: flex;
  align-items: center;
  transition: 0.2s;
}
.remove-upload-btn:hover {
  color: #ef4444;
  transform: scale(1.1);
}

/* List Section */
.list-section {
  flex: 1;
  overflow-y: auto;
  padding: 24px 48px 48px;
  scrollbar-width: thin;
  scrollbar-color: rgba(255,255,255,0.1) transparent;
}
.list-section::-webkit-scrollbar { width: 6px; }
.list-section::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 10px; }

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}
.section-title { font-size: 20px; font-weight: 700; color: #64748b; margin: 0; }

.refresh-indicator {
  display: flex; align-items: center; gap: 12px;
  font-size: 13px; font-weight: 500; color: #818cf8;
}

.doc-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
}

.doc-card {
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.1);
  border-radius: 16px;
  padding: 16px 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  position: relative;
  transition: all 0.3s ease;
  overflow: hidden; /* 关键：防止内部内容撑开卡片 */
  backdrop-filter: blur(10px);
}
.doc-card:hover {
  background: rgba(255,255,255,0.08);
  border-color: rgba(99,102,241,0.4);
  transform: translateY(-2px);
  box-shadow: 0 8px 30px rgba(0,0,0,0.3);
}

.doc-icon {
  width: 44px; height: 44px;
  border-radius: 12px;
  font-size: 22px;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.type-pdf { background: rgba(239,68,68,0.1); color: #ef4444; }
.type-excel { background: rgba(34,197,94,0.1); color: #22c55e; }
.type-markdown { background: rgba(59,130,246,0.1); color: #3b82f6; }
.type-text { background: rgba(148,163,184,0.1); color: #94a3b8; }

.doc-info {
  flex: 1;
  min-width: 0; /* 必须：允许子元素溢出截断 */
}
.doc-name {
  font-size: 14px; font-weight: 700; color: #ffffff; margin: 0 0 4px;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.doc-meta { display: flex; gap: 12px; font-size: 11px; color: #94a3b8; margin-bottom: 6px; }
.doc-status {
  font-size: 11px; font-weight: 700; padding: 2px 10px; border-radius: 8px; text-transform: uppercase;
}
.doc-status-group {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.doc-error-msg {
  font-size: 11px;
  color: #f87171;
  max-width: 200px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  font-style: italic;
}
.doc-running-task {
  font-size: 11px;
  color: #fbbf24;
  display: flex;
  align-items: center;
  gap: 4px;
  max-width: 150px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.spinner-mini {
  width: 10px;
  height: 10px;
  border: 2px solid rgba(251, 191, 36, 0.3);
  border-top-color: #fbbf24;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}
.status-completed { background: rgba(34,197,94,0.1); color: #4ade80; }
.status-processing { background: rgba(234,179,8,0.1); color: #facc15; }
.status-uploading { background: rgba(59,130,246,0.1); color: #60a5fa; }
.status-failed { background: rgba(239,68,68,0.1); color: #f87171; }

.doc-delete {
  position: absolute; top: 16px; right: 16px;
  width: 32px; height: 32px;
  display: flex; align-items: center; justify-content: center;
  background: rgba(239,68,68,0.05);
  border: 1px solid rgba(239,68,68,0.1);
  border-radius: 10px;
  color: #94a3b8; cursor: pointer;
  opacity: 0; transition: all 0.2s;
}
.doc-card:hover .doc-delete { opacity: 1; }
.doc-delete:hover { background: #ef4444; color: #fff; border-color: #ef4444; }

.empty-state {
  text-align: center;
  padding: 80px 0;
}
.empty-icon { font-size: 64px; margin-bottom: 20px; filter: grayscale(1); opacity: 0.3; }

@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
@keyframes dot-flashing { 0% { opacity: 1; } 50%, 100% { opacity: 0.2; } }
.dot-flashing { width: 6px; height: 6px; border-radius: 3px; background: #818cf8; animation: dot-flashing 1s infinite alternate; }

.doc-name {
  font-size: 16px !important; 
  font-weight: 900 !important; 
  color: #000000 !important; 
  margin: 0 0 6px !important;
  overflow: hidden; 
  text-overflow: ellipsis; 
  white-space: nowrap;
}

/* 场景选择器样式 */
.category-picker {
  display: flex;
  align-items: center;
  gap: 10px;
  background: rgba(255, 255, 255, 0.05);
  padding: 8px 16px;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  margin-left: 20px;
}

.picker-label {
  font-size: 13px;
  color: #94a3b8;
  font-weight: 600;
}

.custom-select {
  background: transparent;
  border: none;
  color: #fff;
  font-size: 14px;
  font-weight: 700;
  outline: none;
  cursor: pointer;
}

.custom-select option {
  background: #1e1b4b;
  color: #fff;
}

/* 场景标签样式 */
.doc-category-tag {
  display: inline-block;
  margin-top: 4px;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 6px;
  background: rgba(99, 102, 241, 0.1);
  color: #a5b4fc;
  border: 1px solid rgba(99, 102, 241, 0.2);
}
.doc-category-tag.code { background: rgba(139, 92, 246, 0.1); color: #c4b5fd; border-color: rgba(139, 92, 246, 0.2); }
.doc-category-tag.sales { background: rgba(245, 158, 11, 0.1); color: #fcd34d; border-color: rgba(245, 158, 11, 0.2); }
.doc-category-tag.ecommerce { background: rgba(16, 185, 129, 0.1); color: #6ee7b7; border-color: rgba(16, 185, 129, 0.2); }

/* 筛选工具栏 */
.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
  padding: 4px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 14px;
  border: 1px solid rgba(255, 255, 255, 0.05);
  width: fit-content;
}

.filter-tab {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  border-radius: 10px;
  border: none;
  background: transparent;
  color: #94a3b8;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.filter-tab:hover {
  background: rgba(255, 255, 255, 0.05);
  color: #fff;
}

.filter-tab.active {
  background: rgba(99, 102, 241, 0.15);
  color: #818cf8;
  box-shadow: 0 4px 15px rgba(99, 102, 241, 0.2);
}

.tab-icon {
  font-size: 18px;
}

/* Modal Styles */
.modal-overlay {
  position: fixed; top: 0; left: 0; width: 100%; height: 100%;
  background: rgba(0, 0, 0, 0.8);
  backdrop-filter: blur(8px);
  display: flex; align-items: center; justify-content: center;
  z-index: 1000;
}
.modal-content {
  background: #0f172a;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 24px;
  width: 90%; max-width: 1000px;
  max-height: 85vh;
  display: flex; flex-direction: column;
  overflow: hidden;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
}
.modal-header {
  padding: 24px 32px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  display: flex; justify-content: space-between; align-items: center;
}
.modal-header h3 { margin: 0; font-size: 20px; color: #fff; }
.close-btn { background: none; border: none; color: #94a3b8; cursor: pointer; font-size: 20px; }

.modal-body {
  flex: 1; overflow-y: auto; padding: 32px;
  scrollbar-width: thin;
}

.chunk-list { display: flex; flex-direction: column; gap: 20px; }
.chunk-item {
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 16px;
  padding: 20px;
  position: relative;
}
.chunk-tag {
  position: absolute; top: -10px; left: 20px;
  background: #6366f1; color: #fff;
  padding: 2px 10px; border-radius: 6px;
  font-size: 11px; font-weight: 800;
}
.chunk-title { font-weight: 700; color: #818cf8; margin-bottom: 8px; font-size: 14px; }
.chunk-text { font-size: 14px; color: #cbd5e1; line-height: 1.6; white-space: pre-wrap; }

.doc-chunk-badge {
  background: rgba(99, 102, 241, 0.15);
  color: #a5b4fc;
  padding: 2px 8px;
  border-radius: 6px;
  font-weight: 700;
  margin-left: 8px;
}

.loading-spinner {
  width: 40px; height: 40px;
  border: 4px solid rgba(99, 102, 241, 0.2);
  border-top-color: #6366f1;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 40px auto 20px;
}

.empty-chunks { text-align: center; color: #64748b; padding: 40px; }
</style>
