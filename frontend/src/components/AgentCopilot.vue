<template>
  <div v-if="authStore.isAuthenticated" class="agent-copilot-root">
    <button
      class="fab"
      :style="{ left: fabX + 'px', top: fabY + 'px' }"
      :class="{ open: panelOpen }"
      @mousedown.prevent="startDrag"
      @touchstart.prevent="startDrag"
      @click="onFabClick"
      title="AI Chat Assistant"
    >
      <svg class="fab-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
      </svg>
    </button>

    <Teleport to="body">
      <Transition name="panel">
        <div v-if="panelOpen" class="panel" @click.stop>
          <div class="panel-header">
            <div class="tabs">
              <button
                v-for="tab in tabs"
                :key="tab.id"
                class="tab"
                :class="{ active: activeTab === tab.id }"
                @click="activeTab = tab.id"
              >{{ tab.label }}</button>
            </div>
            <button class="close-btn" @click="panelOpen = false" title="Close">&times;</button>
          </div>

          <div class="panel-body">
            <div v-if="activeTab === 'chat'" class="chat-view">
              <div ref="msgContainer" class="messages">
                <div v-if="currentMessages.length === 0 && !streaming" class="chat-empty">
                  <p>Start a conversation with your AI trading assistant.</p>
                </div>
                <div v-for="msg in currentMessages" :key="msg.id" :class="['message', msg.role]">
                  <div class="msg-bubble">
                    <div v-if="msg.content" class="msg-text">{{ msg.content }}</div>
                    <div v-if="msg.suggestion" class="suggestion-card" :class="'sug-' + msg.suggestion.status">
                      <div class="sug-header">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="sug-icon">
                          <polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/>
                          <polyline points="16 7 22 7 22 13"/>
                        </svg>
                        <span class="sug-title">{{ msg.suggestion.trigger_type === 'user_command' ? '📋 已为您准备好以下交易指令' : '💡 AI 为您生成以下交易建议' }}</span>
                      </div>
                      <div class="sug-body">
                        <div class="sug-row">
                          <span class="sug-label">标的 Symbol</span>
                          <span class="sug-value sug-symbol">{{ msg.suggestion.symbol_code }}</span>
                        </div>
                        <div class="sug-row">
                          <span class="sug-label">方向 Action</span>
                          <span class="sug-value" :class="msg.suggestion.side === 'BUY' ? 'text-long' : 'text-short'">
                            {{ msg.suggestion.action === 'open' ? (msg.suggestion.side === 'BUY' ? '买入开多 Long' : '卖出开空 Short') : (msg.suggestion.side === 'BUY' ? '买入平空 Close Short' : '卖出平多 Close Long') }}
                          </span>
                        </div>
                        <div class="sug-row">
                          <span class="sug-label">数量 Quantity</span>
                          <span class="sug-value">{{ msg.suggestion.quantity }} {{ msg.suggestion.symbol_code }}</span>
                        </div>
                        <div class="sug-row">
                          <span class="sug-label">订单类型 Type</span>
                          <span class="sug-value">{{ msg.suggestion.order_type === 'LIMIT' ? '限价单 Limit' : '市价单 Market' }}</span>
                        </div>
                        <div v-if="msg.suggestion.price" class="sug-row">
                          <span class="sug-label">价格 Price</span>
                          <span class="sug-value">${{ Number(msg.suggestion.price).toFixed(2) }}</span>
                        </div>
                      </div>
                      <div v-if="msg.suggestion.status === 'pending'" class="sug-actions">
                        <button class="sug-btn sug-btn-confirm" :disabled="sugLoading === msg.suggestion.suggestion_id" @click.stop="handleConfirmSuggestion(msg)">
                          <span v-if="sugLoading === msg.suggestion.suggestion_id" class="sug-spinner"></span>
                          确认执行 Confirm
                        </button>
                        <button class="sug-btn sug-btn-ignore" :disabled="sugLoading === msg.suggestion.suggestion_id" @click.stop="handleIgnoreSuggestion(msg)">
                          忽略 Ignore
                        </button>
                      </div>
                      <div v-else class="sug-status">
                        <span v-if="msg.suggestion.status === 'confirmed'" class="sug-status-confirmed">✅ 已执行 Confirmed</span>
                        <span v-else-if="msg.suggestion.status === 'expired'" class="sug-status-expired">⏰ 已过期 Expired</span>
                        <span v-else-if="msg.suggestion.status === 'ignored'" class="sug-status-ignored">🚫 已忽略 Ignored</span>
                      </div>
                    </div>
                  </div>
                </div>
                <div v-if="streaming && streamingText" class="message assistant">
                  <div class="msg-bubble">{{ streamingText }}<span class="cursor-blink">|</span></div>
                </div>
                <div v-if="streaming && !streamingText" class="message assistant">
                  <div class="msg-bubble thinking">Thinking<span class="dots">...</span></div>
                </div>
                <div ref="msgEnd" />
              </div>

              <div class="input-area">
                <div class="input-actions">
                  <button class="attach-btn" @click="toggleAttachMenu" title="Upload document (PDF/TXT/MD/CSV)">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:18px;height:18px"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
                  </button>
                  <input ref="fileInputRef" type="file" accept=".pdf,.txt,.md,.csv" style="display:none" @change="onFileSelected" />
                  <div v-if="uploading" class="upload-spinner"></div>
                  <Transition name="dropdown">
                    <div v-if="attachMenuOpen" class="attach-menu" @click.stop>
                      <button class="attach-menu-item" @click="triggerUpload">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                        Upload Document
                      </button>
                      <button class="attach-menu-item" @click="openDocModal">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
                        Manage Documents
                      </button>
                    </div>
                  </Transition>
                </div>
                <textarea
                  ref="inputEl"
                  v-model="input"
                  class="chat-input"
                  placeholder="Ask anything about trading..."
                  rows="1"
                  :disabled="streaming"
                  @keydown.enter.exact.prevent="sendMessage"
                  @input="autoResize"
                ></textarea>
                <button
                  class="btn btn-primary send-btn"
                  :disabled="streaming || !input.trim()"
                  @click="sendMessage"
                >
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="send-icon">
                    <line x1="22" y1="2" x2="11" y2="13"/>
                    <polygon points="22 2 15 22 11 13 2 9 22 2"/>
                  </svg>
                </button>
              </div>
            </div>

            <div v-if="activeTab === 'history'" class="history-view">
              <button class="btn btn-primary newchat-btn" @click="startNewChat">+ New Chat</button>
              <div v-if="conversations.length === 0" class="history-empty">
                <p>No conversations yet.</p>
              </div>
              <div v-for="conv in conversations" :key="conv.conversation_id" class="history-item" @click="loadConversation(conv.conversation_id)">
                <div class="history-title">{{ conv.title || 'Untitled' }}</div>
                <div class="history-time">{{ formatTime(conv.updated_at) }}</div>
                <button class="history-delete" @click.stop="handleDeleteConv(conv.conversation_id)" title="Delete">&times;</button>
              </div>
            </div>

                        <div v-if="activeTab === 'settings'" class="settings-view">
              <div class="settings-card">
                <div class="form-group">
                  <label class="form-label">API Key</label>
                  <input
                    v-model="copilotSettings.apiKey"
                    type="password"
                    class="form-input"
                    placeholder="Override default API key (optional)"
                    autocomplete="off"
                  />
                </div>
                <div class="form-group">
                  <label class="form-label">Model</label>
                  <input
                    v-model="copilotSettings.model"
                    type="text"
                    class="form-input"
                    placeholder="e.g. deepseek-chat (default)"
                  />
                </div>
                <div class="form-group">
                  <label class="form-label">System Prompt</label>
                  <textarea
                    v-model="copilotSettings.systemPrompt"
                    class="form-input form-textarea"
                    placeholder="Custom system prompt (optional)"
                    rows="3"
                  ></textarea>
                </div>
                <div class="form-group form-toggle">
                  <label class="form-label">Plan Mode</label>
                  <label class="toggle">
                    <input v-model="copilotSettings.planMode" type="checkbox" class="toggle-input" />
                    <span class="toggle-slider"></span>
                  </label>
                  <span class="toggle-hint">Think step-by-step before answering</span>
                </div>
                <p class="settings-note">
                  Settings are saved locally in your browser. Leave fields empty to use server defaults.
                </p>
              </div>
            </div>          </div>
        </div>
      </Transition>
    </Teleport>
    <Teleport to="body">
      <Transition name="modal">
        <div v-if="docModalOpen" class="modal-overlay" @click="docModalOpen = false">
          <div class="modal-content" @click.stop>
            <div class="modal-header">
              <h3>Uploaded Documents</h3>
              <button class="modal-close" @click="docModalOpen = false">&times;</button>
            </div>
            <div v-if="deleteMessage" :class="['doc-toast', 'doc-toast-' + deleteMessage.type]">
              {{ deleteMessage.text }}
            </div>
            <div v-if="documents.length === 0" class="modal-empty">
              <p>No documents uploaded yet.</p>
            </div>
            <table v-else class="doc-table">
              <thead>
                <tr>
                  <th>File Name</th><th>Type</th><th>Size</th><th>Chunks</th><th>Status</th><th>Uploaded</th><th></th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="doc in documents" :key="doc.document_id">
                  <td>{{ doc.filename }}</td>
                  <td><span class="badge">{{ doc.file_type.toUpperCase() }}</span></td>
                  <td>{{ formatSize(doc.file_size) }}</td>
                  <td>{{ doc.chunk_count }}</td>
                  <td><span :class="['badge', statusClass(doc.status)]" :title="doc.error_message || ''">{{ doc.status }}</span></td>
                  <td class="text-muted">{{ formatTime(doc.created_at) }}</td>
                <td>
                    <button class="btn-icon" @click="handleDeleteDoc(doc.document_id)" title="Delete">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width:16px;height:16px"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, reactive, watch, nextTick, onBeforeUnmount } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { streamChat, getConversations, getConversation, deleteConversation, confirmSuggestion, ignoreSuggestion } from '@/api/chat'
import { uploadDocument, getDocuments, deleteDocument } from '@/api/documents'

const authStore = useAuthStore()


// --- Settings state (localStorage) ---
const STORAGE_KEY = 'copilot-settings'

const copilotSettings = reactive({
  apiKey: '',
  model: '',
  systemPrompt: '',
  planMode: false,
})

function loadSettings() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved) {
      const parsed = JSON.parse(saved)
      copilotSettings.apiKey = parsed.apiKey || ''
      copilotSettings.model = parsed.model || ''
      copilotSettings.systemPrompt = parsed.systemPrompt || ''
      copilotSettings.planMode = !!parsed.planMode
    }
  } catch { /* ignore */ }
}

watch(
  () => ({ ...copilotSettings }),
  (val) => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(val))
  },
  { deep: true }
)

loadSettings()

// --- Fab drag state ---
const fabX = ref(window.innerWidth - 72)
const fabY = ref(window.innerHeight - 72)
let dragStartX = 0, dragStartY = 0
let fabStartX = 0, fabStartY = 0
let hasDragged = false

function startDrag(e) {
  const pt = e.touches ? e.touches[0] : e
  dragStartX = pt.clientX
  dragStartY = pt.clientY
  fabStartX = fabX.value
  fabStartY = fabY.value
  hasDragged = false
  document.addEventListener('mousemove', onDrag)
  document.addEventListener('mouseup', stopDrag)
  document.addEventListener('touchmove', onDrag, { passive: false })
  document.addEventListener('touchend', stopDrag)
}

function onDrag(e) {
  const pt = e.touches ? e.touches[0] : e
  const dx = pt.clientX - dragStartX
  const dy = pt.clientY - dragStartY
  if (Math.abs(dx) > 4 || Math.abs(dy) > 4) hasDragged = true
  fabX.value = Math.max(0, Math.min(window.innerWidth - 56, fabStartX + dx))
  fabY.value = Math.max(0, Math.min(window.innerHeight - 56, fabStartY + dy))
}

function stopDrag() {
  document.removeEventListener('mousemove', onDrag)
  document.removeEventListener('mouseup', stopDrag)
  document.removeEventListener('touchmove', onDrag)
  document.removeEventListener('touchend', stopDrag)
}

function onFabClick() {
  if (hasDragged) return
  panelOpen.value = !panelOpen.value
}

// --- Panel state ---
const panelOpen = ref(false)
const activeTab = ref('chat')
const tabs = [
  { id: 'chat', label: 'Chat' },
  { id: 'history', label: 'History' },
  { id: 'settings', label: 'Settings' },
]

// --- Chat state ---
const input = ref('')
const inputEl = ref(null)
const msgContainer = ref(null)
const msgEnd = ref(null)
const streaming = ref(false)
const streamingText = ref('')
const currentConversationId = ref(null)
const currentMessages = ref([])
let msgIdCounter = 0
let abortController = null

function scrollToBottom() {
  nextTick(() => msgEnd.value?.scrollIntoView({ behavior: 'smooth' }))
}

function autoResize() {
  const el = inputEl.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 120) + 'px'
}

async function sendMessage() {
  const text = input.value.trim()
  if (!text || streaming.value) return

  input.value = ''
  autoResize()

  const userMsg = { id: ++msgIdCounter, role: 'user', content: text }
  currentMessages.value.push(userMsg)
  scrollToBottom()

  streaming.value = true
  streamingText.value = ''

  try {
    abortController = new AbortController()
    const gen = streamChat(text, currentConversationId.value, copilotSettings)

    for await (const { event, data } of gen) {
      if (event === 'token') {
        streamingText.value = data.content
        scrollToBottom()
      } else if (event === 'suggestion') {
        // US 5.5: trading suggestion — create assistant message with suggestion card
        const sugMsg = {
          id: ++msgIdCounter,
          role: 'assistant',
          content: streamingText.value || '',
          suggestion: {
            suggestion_id: data.suggestion_id,
            message_id: data.message_id,
            trigger_type: data.trigger_type,
            status: 'pending',
            action: data.action,
            symbol_code: data.symbol_code,
            side: data.side,
            quantity: data.quantity,
            order_type: data.order_type,
            price: data.price,
          },
        }
        currentMessages.value.push(sugMsg)
        streamingText.value = ''
        scrollToBottom()
      } else if (event === 'done') {
        if (data.conversation_id) {
          currentConversationId.value = data.conversation_id
        }
        // Push remaining streaming text as assistant message (skip if suggestion already created)
        const lastMsg = currentMessages.value[currentMessages.value.length - 1]
        const hasSuggestion = lastMsg && lastMsg.role === 'assistant' && lastMsg.suggestion
        if (streamingText.value && !hasSuggestion) {
          currentMessages.value.push({
            id: ++msgIdCounter,
            role: 'assistant',
            content: streamingText.value,
          })
        }
        streamingText.value = ''
        scrollToBottom()
        conversationsDirty.value = true
      } else if (event === 'error') {
        const errMsg = data.message || 'An error occurred'
        currentMessages.value.push({
          id: ++msgIdCounter,
          role: 'assistant',
          content: 'Error: ' + errMsg,
        })
        streamingText.value = ''
      }
    }
  } catch (err) {
    currentMessages.value.push({
      id: ++msgIdCounter,
      role: 'assistant',
      content: 'Error: ' + (err.message || 'Request failed'),
    })
    streamingText.value = ''
  } finally {
    streaming.value = false
    abortController = null
    scrollToBottom()
  }
}

function startNewChat() {
  currentConversationId.value = null
  currentMessages.value = []
  activeTab.value = 'chat'
  nextTick(() => inputEl.value?.focus())
}

// --- History state ---
const conversations = ref([])
const conversationsDirty = ref(true)

async function fetchConversations() {
  try {
    const data = await getConversations(1, 50)
    conversations.value = data
    conversationsDirty.value = false
  } catch {
    // silently fail
  }
}

async function loadConversation(id) {
  try {
    const conv = await getConversation(id)
    currentConversationId.value = id
    currentMessages.value = (conv.messages || []).map(m => {
      const msg = {
        id: ++msgIdCounter,
        role: m.role,
        content: m.content,
      }
      // US 5.5: attach suggestion state from LEFT JOIN'd data
      if (m.suggestion) {
        msg.suggestion = m.suggestion
      }
      return msg
    })
    activeTab.value = 'chat'
    nextTick(() => scrollToBottom())
  } catch {
    // silently fail
  }
}

async function handleDeleteConv(id) {
  await deleteConversation(id)
  conversations.value = conversations.value.filter(c => c.conversation_id !== id)
  if (currentConversationId.value === id) {
    startNewChat()
  }
}

// --- US 5.5: Suggestion confirm / ignore ---
const sugLoading = ref(null)

async function handleConfirmSuggestion(msg) {
  if (!currentConversationId.value) return
  try {
    sugLoading.value = msg.suggestion.suggestion_id
    const result = await confirmSuggestion(currentConversationId.value, msg.suggestion.suggestion_id)
    msg.suggestion.status = 'confirmed'
    if (result.order_id) {
      currentMessages.value.push({
        id: ++msgIdCounter,
        role: 'assistant',
        content: `✅ 交易已执行！订单号 Order #${result.order_id} — ${msg.suggestion.symbol_code} ${msg.suggestion.side} ${msg.suggestion.quantity}`,
      })
      scrollToBottom()
    }
  } catch (err) {
    const detail = err.message || 'Confirmation failed'
    currentMessages.value.push({
      id: ++msgIdCounter,
      role: 'assistant',
      content: `❌ 确认失败 Confirmation failed: ${detail}`,
    })
    scrollToBottom()
  } finally {
    sugLoading.value = null
  }
}

async function handleIgnoreSuggestion(msg) {
  try {
    sugLoading.value = msg.suggestion.suggestion_id
    await ignoreSuggestion(msg.suggestion.suggestion_id)
    msg.suggestion.status = 'ignored'
  } catch (err) {
    // best-effort: update UI even if API fails
    msg.suggestion.status = 'ignored'
  } finally {
    sugLoading.value = null
  }
}

function formatTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  const now = new Date()
  const diff = now - d
  if (diff < 60000) return 'Just now'
  if (diff < 3600000) return Math.floor(diff / 60000) + 'm ago'
  if (diff < 86400000) return Math.floor(diff / 3600000) + 'h ago'
  return d.toLocaleDateString()
}

// --- Document attach & management state ---
const attachMenuOpen = ref(false)
const fileInputRef = ref(null)
const uploading = ref(false)
const docModalOpen = ref(false)
const documents = ref([])
let pollingInterval = null

function toggleAttachMenu() {
  attachMenuOpen.value = !attachMenuOpen.value
}

function triggerUpload() {
  attachMenuOpen.value = false
  nextTick(() => fileInputRef.value?.click())
}

  async function onFileSelected(event) {
    const file = event.target.files?.[0]
    if (!file) return
    uploading.value = true
    try {
      const result = await uploadDocument(file)
      await fetchDocuments()
      currentMessages.value.push({
        id: ++msgIdCounter,
        role: 'assistant',
        content: `Document uploaded: **${file.name}** (${formatSize(file.size)}). ${result.message || 'Processing in background.'}`,
      })
      scrollToBottom()
    } catch (err) {
      console.error('Upload failed:', err)
      const detail = err.response?.data?.detail || err.message || 'Unknown error'
      currentMessages.value.push({
        id: ++msgIdCounter,
        role: 'assistant',
        content: `Upload failed: ${detail}`,
      })
      scrollToBottom()
    } finally {
      uploading.value = false
      event.target.value = ''
      attachMenuOpen.value = false
    }
  }

function openDocModal() {
  attachMenuOpen.value = false
  docModalOpen.value = true
  fetchDocuments()
}

const deleteMessage = ref(null)
let deleteMessageTimeout = null

function showDeleteMessage(msg, type = 'success') {
  deleteMessage.value = { text: msg, type }
  if (deleteMessageTimeout) clearTimeout(deleteMessageTimeout)
  deleteMessageTimeout = setTimeout(() => { deleteMessage.value = null }, 4000)
}

async function fetchDocuments() {
  try {
    documents.value = await getDocuments()
    updatePolling()
  } catch { /* ignore */ }
}

async function handleDeleteDoc(id) {
  if (!confirm('Delete this document and its vectors?')) return
  try {
    await deleteDocument(id)
    showDeleteMessage('Document deleted successfully')
    await fetchDocuments()
  } catch (err) {
    console.error('Delete failed:', err)
    const detail = err.response?.data?.detail || err.message || 'Unknown error'
    showDeleteMessage('Delete failed: ' + detail, 'error')
  }
}

function hasProcessingDocs() {
  return documents.value.some(d => d.status === 'processing')
}

function updatePolling() {
  if (docModalOpen.value && hasProcessingDocs()) {
    if (!pollingInterval) {
      pollingInterval = setInterval(fetchDocuments, 3000)
    }
  } else {
    if (pollingInterval) {
      clearInterval(pollingInterval)
      pollingInterval = null
    }
  }
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1048576).toFixed(1) + ' MB'
}

function statusClass(status) {
  return { processing: 'badge-warning', completed: 'badge-success', error: 'badge-danger' }[status] || ''
}

// watch panel open → refresh conversations
watch(panelOpen, (val) => {
  if (val && conversationsDirty.value) fetchConversations()
})

watch(activeTab, (tab) => {
  if (tab === 'history' && conversationsDirty.value) fetchConversations()
})
watch(docModalOpen, (open) => {
  if (!open && pollingInterval) {
    clearInterval(pollingInterval)
    pollingInterval = null
  }
})

onBeforeUnmount(() => {
  if (abortController) abortController.abort()
  if (pollingInterval) clearInterval(pollingInterval)
  stopDrag()
})
</script>

<style>
.agent-copilot-root {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 9999;
}

.fab {
  position: fixed;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  border: none;
  background: var(--primary-color);
  color: #fff;
  cursor: grab;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 14px rgba(79, 70, 229, 0.4);
  pointer-events: auto;
  transition: transform 0.2s, box-shadow 0.2s, background 0.2s;
  user-select: none;
  -webkit-user-select: none;
}

.fab:active {
  cursor: grabbing;
}

.fab:hover {
  transform: scale(1.08);
  box-shadow: 0 6px 20px rgba(79, 70, 229, 0.5);
}

.fab.open {
  background: var(--danger-color);
  box-shadow: 0 4px 14px rgba(239, 68, 68, 0.4);
}

.fab-icon {
  width: 24px;
  height: 24px;
}

/* Panel */
.panel {
  position: fixed;
  bottom: 24px;
  right: 24px;
  width: 380px;
  height: 520px;
  max-height: calc(100vh - 48px);
  background: var(--card-bg);
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  pointer-events: auto;
  z-index: 10000;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 12px;
  border-bottom: 1px solid var(--border-color);
  flex-shrink: 0;
}

.tabs {
  display: flex;
  gap: 0;
}

.tab {
  padding: 12px 14px;
  border: none;
  background: none;
  color: var(--text-secondary);
  font-size: 0.8rem;
  font-weight: 500;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  transition: color 0.2s, border-color 0.2s;
}

.tab:hover {
  color: var(--text-primary);
}

.tab.active {
  color: var(--primary-color);
  border-bottom-color: var(--primary-color);
}

.close-btn {
  width: 32px;
  height: 32px;
  border: none;
  background: none;
  font-size: 1.3rem;
  color: var(--text-secondary);
  cursor: pointer;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.close-btn:hover {
  background: var(--bg-color);
  color: var(--text-primary);
}

.panel-body {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

/* Chat view */
.chat-view {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.chat-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  font-size: 0.85rem;
  text-align: center;
  padding: 20px;
}

.message {
  display: flex;
}

.message.user {
  justify-content: flex-end;
}

.message.assistant {
  justify-content: flex-start;
}

.msg-bubble {
  max-width: 85%;
  padding: 10px 14px;
  border-radius: 14px;
  font-size: 0.85rem;
  line-height: 1.5;
  word-break: break-word;
}

.message.user .msg-bubble {
  background: var(--primary-color);
  color: #fff;
  border-bottom-right-radius: 4px;
}

.message.assistant .msg-bubble {
  background: var(--bg-color);
  color: var(--text-primary);
  border-bottom-left-radius: 4px;
}

.msg-bubble.thinking {
  color: var(--text-secondary);
  font-style: italic;
}

.cursor-blink {
  animation: blink 1s step-end infinite;
}

@keyframes blink {
  50% { opacity: 0; }
}

@keyframes dots {
  0%, 20% { content: '.'; }
  40% { content: '..'; }
  60%, 100% { content: '...'; }
}

/* Input area */
.input-area {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  padding: 10px 12px;
  border-top: 1px solid var(--border-color);
  flex-shrink: 0;
}

.chat-input {
  flex: 1;
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 8px 12px;
  font-size: 0.85rem;
  font-family: inherit;
  resize: none;
  outline: none;
  line-height: 1.4;
  max-height: 120px;
  background: var(--bg-color);
}

.chat-input:focus {
  border-color: var(--primary-color);
  box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
}

.send-btn {
  width: 38px;
  height: 38px;
  padding: 0;
  border-radius: 50%;
  flex-shrink: 0;
}

.send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.send-icon {
  width: 18px;
  height: 18px;
}

/* History view */
.history-view {
  padding: 12px;
  overflow-y: auto;
  flex: 1;
}

.newchat-btn {
  width: 100%;
  margin-bottom: 12px;
}

.history-empty {
  text-align: center;
  color: var(--text-secondary);
  font-size: 0.85rem;
  padding: 24px 0;
}

.history-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.15s;
}

.history-item:hover {
  background: var(--bg-color);
}

.history-title {
  flex: 1;
  font-size: 0.85rem;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.history-time {
  font-size: 0.7rem;
  color: var(--text-secondary);
  white-space: nowrap;
}

.history-delete {
  width: 24px;
  height: 24px;
  border: none;
  background: none;
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 1rem;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.history-delete:hover {
  background: #fee2e2;
  color: var(--danger-color);
}

/* Settings view */
.settings-view {
  padding: 16px;
  overflow-y: auto;
  flex: 1;
}

.settings-card {
  background: var(--bg-color);
  border-radius: 10px;
  padding: 4px 0;
}

.settings-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  border-bottom: 1px solid var(--border-color);
}

.settings-row:last-child {
  border-bottom: none;
}

.settings-label {
  font-size: 0.85rem;
  font-weight: 500;
  color: var(--text-primary);
}

.settings-value {
  font-size: 0.8rem;
  color: var(--text-secondary);
}


/* Settings form */
.settings-card .form-group {
  margin-bottom: 14px;
  padding: 0;
}

.settings-card .form-label {
  display: block;
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 5px;
}

.settings-card .form-input {
  width: 100%;
  padding: 8px 10px;
  border: 1px solid var(--border-color);
  border-radius: 8px;
  font-size: 0.82rem;
  font-family: inherit;
  background: var(--card-bg);
  outline: none;
  transition: border-color 0.2s;
  box-sizing: border-box;
}

.settings-card .form-input:focus {
  border-color: var(--primary-color);
  box-shadow: 0 0 0 2px rgba(79, 70, 229, 0.15);
}

.settings-card .form-textarea {
  resize: vertical;
  min-height: 60px;
  line-height: 1.4;
}

.form-toggle {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.toggle {
  position: relative;
  display: inline-block;
  width: 40px;
  height: 22px;
  flex-shrink: 0;
}

.toggle-input {
  opacity: 0;
  width: 0;
  height: 0;
  position: absolute;
}

.toggle-slider {
  position: absolute;
  cursor: pointer;
  inset: 0;
  background: var(--border-color);
  border-radius: 22px;
  transition: background 0.2s;
}

.toggle-slider::before {
  content: "";
  position: absolute;
  height: 18px;
  width: 18px;
  left: 2px;
  bottom: 2px;
  background: #fff;
  border-radius: 50%;
  transition: transform 0.2s;
}

.toggle-input:checked + .toggle-slider {
  background: var(--primary-color);
}

.toggle-input:checked + .toggle-slider::before {
  transform: translateX(18px);
}

.toggle-hint {
  font-size: 0.72rem;
  color: var(--text-secondary);
}

.settings-note {
  font-size: 0.7rem;
  color: var(--text-secondary);
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid var(--border-color);
  line-height: 1.4;
}

/* Transition */
.panel-enter-active {
  transition: all 0.25s ease-out;
}

.panel-leave-active {
  transition: all 0.2s ease-in;
}

.panel-enter-from,
.panel-leave-to {
  opacity: 0;
  transform: translateY(16px) scale(0.96);
}

/* Mobile */
@media (max-width: 768px) {
  .panel {
    inset: 0;
    width: 100%;
    height: 100%;
    max-height: 100vh;
    border-radius: 0;
    bottom: auto;
    right: auto;
  }

  .panel-enter-from,
  .panel-leave-to {
    opacity: 0;
    transform: translateY(24px) scale(0.98);
  }
}

/* ── Document attach button & menu ── */
.input-actions {
  display: flex;
  align-items: flex-end;
  gap: 4px;
  flex-shrink: 0;
}
.attach-btn {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  border: 1px solid var(--border-color);
  background: var(--card-bg);
  color: var(--text-secondary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.15s;
  flex-shrink: 0;
}
.attach-btn:hover {
  background: var(--bg-color);
  color: var(--primary-color);
  border-color: var(--primary-color);
}
.attach-btn svg {
  width: 18px;
  height: 18px;
}
/* Attach menu dropdown (absolute positioned) */
.attach-menu {
  position: absolute;
  bottom: 46px;
  left: 0;
  background: var(--card-bg);
  border-radius: 10px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.15);
  padding: 6px;
  z-index: 10001;
  min-width: 200px;
}
.attach-menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 10px 14px;
  border: none;
  background: none;
  font-size: 0.85rem;
  color: var(--text-primary);
  cursor: pointer;
  border-radius: 8px;
  transition: background 0.15s;
}
.attach-menu-item:hover {
  background: var(--bg-color);
}
.attach-menu-item svg {
  width: 18px;
  height: 18px;
  color: var(--text-secondary);
  flex-shrink: 0;
}

/* Upload spinner */
.upload-spinner {
  width: 18px;
  height: 18px;
  border: 2px solid var(--border-color);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ── Document management modal ── */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 20000;
}
.modal-content {
  background: var(--card-bg);
  border-radius: 12px;
  width: 680px;
  max-width: 90vw;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 8px 40px rgba(0,0,0,0.2);
}
.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 20px;
  border-bottom: 1px solid var(--border-color);
}
.modal-header h3 {
  font-size: 1rem;
  font-weight: 600;
}
.modal-close {
  width: 32px;
  height: 32px;
  border: none;
  background: none;
  font-size: 1.3rem;
  cursor: pointer;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.modal-close:hover {
  background: var(--bg-color);
}
.modal-empty {
  padding: 40px 20px;
  text-align: center;
  color: var(--text-secondary);
}

/* Doc table inside modal */
.doc-table {
  width: 100%;
  border-collapse: collapse;
  overflow-y: auto;
  display: block;
}
.doc-table thead {
  display: table;
  width: 100%;
  table-layout: fixed;
}
.doc-table tbody {
  display: block;
  max-height: 50vh;
  overflow-y: auto;
}
.doc-table tbody tr {
  display: table;
  width: 100%;
  table-layout: fixed;
}
.doc-table th,
.doc-table td {
  padding: 10px 14px;
  text-align: left;
  font-size: 0.82rem;
}
.doc-table th {
  font-weight: 600;
  color: var(--text-secondary);
  font-size: 0.72rem;
  text-transform: uppercase;
  border-bottom: 1px solid var(--border-color);
}
.doc-table td {
  border-bottom: 1px solid var(--border-color);
}
.doc-table tbody tr:hover {
  background: var(--bg-color);
}

/* Reused badge style */
.badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 0.7rem;
  font-weight: 500;
}
.badge-success {
  background: #d1fae5;
  color: #065f46;
}
.badge-warning {
  background: #fef3c7;
  color: #92400e;
}
.badge-danger {
  background: #fee2e2;
  color: #991b1b;
}

/* Icon button for table actions */
.btn-icon {
  width: 30px;
  height: 30px;
  border: none;
  background: none;
  cursor: pointer;
  border-radius: 6px;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
}
.btn-icon:hover {
  background: #fee2e2;
  color: var(--danger-color);
}
.btn-icon svg {
  width: 16px;
  height: 16px;
}

/* Toast notification in document modal */
.doc-toast {
  margin: 12px 20px 0;
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 0.82rem;
  font-weight: 500;
  animation: toastIn 0.3s ease-out;
}
.doc-toast-success {
  background: #d1fae5;
  color: #065f46;
  border: 1px solid #a7f3d0;
}
.doc-toast-error {
  background: #fee2e2;
  color: #991b1b;
  border: 1px solid #fecaca;
}
@keyframes toastIn {
  from { opacity: 0; transform: translateY(-8px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Dropdown & modal transitions */
.dropdown-enter-active,
.dropdown-leave-active {
  transition: opacity 0.15s, transform 0.15s;
}
.dropdown-enter-from,
.dropdown-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s;
}
.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}
.modal-enter-active .modal-content {
  transition: transform 0.2s;
}
.modal-enter-from .modal-content {
  transform: scale(0.95) translateY(8px);
}
.modal-leave-to .modal-content {
  transform: scale(0.95) translateY(8px);
}

/* ── US 5.5: Suggestion card inside chat bubble ── */
.msg-text {
  white-space: pre-wrap;
}
.suggestion-card {
  margin-top: 10px;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid var(--border-color);
  font-size: 0.8rem;
}
.sug-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  background: #f0fdf4;
  border-bottom: 1px solid var(--border-color);
}
.sug-icon {
  width: 20px;
  height: 20px;
  color: var(--primary-color);
  flex-shrink: 0;
}
.sug-title {
  font-weight: 600;
  color: #065f46;
}
.sug-body {
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  background: var(--card-bg);
}
.sug-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.sug-label {
  color: var(--text-secondary);
  font-size: 0.72rem;
}
.sug-value {
  font-weight: 600;
  font-size: 0.82rem;
}
.sug-symbol {
  color: var(--primary-color);
}
.text-long {
  color: #16a34a;
}
.text-short {
  color: #dc2626;
}
.sug-actions {
  display: flex;
  gap: 8px;
  padding: 10px 12px;
  background: var(--bg-color);
  border-top: 1px solid var(--border-color);
}
.sug-btn {
  flex: 1;
  padding: 8px 0;
  border: none;
  border-radius: 8px;
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}
.sug-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.sug-btn-confirm {
  background: var(--primary-color);
  color: #fff;
}
.sug-btn-confirm:hover:not(:disabled) {
  background: #4338ca;
}
.sug-btn-ignore {
  background: var(--card-bg);
  color: var(--text-secondary);
  border: 1px solid var(--border-color);
}
.sug-btn-ignore:hover:not(:disabled) {
  background: #fee2e2;
  color: var(--danger-color);
  border-color: var(--danger-color);
}
.sug-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255,255,255,0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}
.sug-status {
  padding: 10px 12px;
  text-align: center;
  font-weight: 600;
  font-size: 0.82rem;
  background: var(--bg-color);
  border-top: 1px solid var(--border-color);
}
.sug-status-confirmed {
  color: #16a34a;
}
.sug-status-expired {
  color: var(--text-secondary);
}
.sug-status-ignored {
  color: var(--text-secondary);
}

/* Suggestion state tints */
.sug-confirmed { border-color: #16a34a; }
.sug-confirmed .sug-header { background: #f0fdf4; }
.sug-ignored { opacity: 0.6; }
.sug-expired { opacity: 0.5; }
</style>
