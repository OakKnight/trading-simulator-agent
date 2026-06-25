<template>
  <div class="container admin-page">
    <div class="admin-header">
      <div>
        <h1 class="page-title">Admin Panel</h1>
        <p class="page-subtitle">Manage users, symbols, and system settings from one place.</p>
      </div>
      <div class="header-stats">
        <div class="stat-pill">
          <span class="stat-label">Users</span>
          <strong>{{ users.length }}</strong>
        </div>
        <div class="stat-pill">
          <span class="stat-label">Symbols</span>
          <strong>{{ adminSymbols.length }}</strong>
        </div>
      </div>
    </div>

    <div class="admin-tabs">
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'users' }"
        @click="activeTab = 'users'"
      >
        User Management
      </button>
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'symbols' }"
        @click="activeTab = 'symbols'"
      >
        Symbol Management
      </button>
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'config' }"
        @click="activeTab = 'config'"
      >
        System Config
      </button>
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'feeds' }"
        @click="activeTab = 'feeds'"
      >
        Data Feeds
      </button>
    </div>

    <div v-if="activeTab === 'users'" class="admin-grid">
      <div class="card">
        <h2 class="card-title">Create User</h2>
        <form @submit.prevent="handleCreateUser" class="stack-form">
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Username</label>
              <input v-model.trim="newUser.username" type="text" class="form-input" placeholder="e.g., trader01" required />
            </div>
            <div class="form-group">
              <label class="form-label">Email</label>
              <input v-model.trim="newUser.email" type="email" class="form-input" placeholder="optional@example.com" />
            </div>
          </div>

          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Password</label>
              <input v-model="newUser.password" type="password" class="form-input" placeholder="At least 6 characters" required />
            </div>
            <div class="form-group">
              <label class="form-label">Role</label>
              <select v-model="newUser.role" class="form-select">
                <option value="user">User</option>
                <option value="admin">Admin</option>
              </select>
            </div>
          </div>

          <div class="form-group">
            <label class="form-label">Initial Balance</label>
            <input v-model.number="newUser.initial_balance" type="number" min="0" step="0.01" class="form-input" placeholder="Leave empty to use system default" />
          </div>

          <div v-if="userError" class="error-message">{{ userError }}</div>
          <div v-if="userSuccess" class="success-message">{{ userSuccess }}</div>

          <button type="submit" class="btn btn-primary" :disabled="loadingUsers">
            {{ loadingUsers ? 'Creating...' : 'Create User' }}
          </button>
        </form>
      </div>

      <div class="card">
        <div class="section-header">
          <div>
            <h2 class="card-title">User List</h2>
            <p class="section-caption">Includes account balances and quick access to recent transactions.</p>
          </div>
          <button class="btn btn-outline" @click="loadUsers" :disabled="loadingUsers">Refresh</button>
        </div>

        <div v-if="usersError" class="error-message">{{ usersError }}</div>
        <div v-if="users.length === 0" class="empty-state">No users found</div>

        <div v-else class="table-wrap">
          <table class="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Username</th>
                <th>Role</th>
                <th>Balance</th>
                <th>Created At</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in users" :key="user.user_id">
                <td>{{ user.user_id }}</td>
                <td>
                  <div class="primary-cell">{{ user.username }}</div>
                  <div class="secondary-cell">{{ user.email || 'No email' }}</div>
                </td>
                <td>
                  <span class="badge" :class="user.role === 'admin' ? 'badge-danger' : 'badge-success'">
                    {{ user.role }}
                  </span>
                </td>
                <td>${{ formatBalance(user.account?.balance) }}</td>
                <td>{{ formatDate(user.created_at) }}</td>
                <td>
                  <div class="table-actions">
                    <button class="btn btn-sm btn-outline" @click="handleViewTransactions(user)">
                      Transactions
                    </button>
                    <button
                      class="btn btn-sm btn-danger"
                      @click="handleDeleteUser(user)"
                      :disabled="deletingUserId === user.user_id"
                    >
                      {{ deletingUserId === user.user_id ? 'Deleting...' : 'Delete' }}
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div v-if="activeTab === 'symbols'" class="admin-grid">
      <div class="card">
        <h2 class="card-title">Create Symbol</h2>
        <form @submit.prevent="handleCreateSymbol" class="stack-form">
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Symbol Code</label>
              <input v-model.trim="newSymbol.symbol_code" type="text" class="form-input" placeholder="e.g., BTCUSD" required />
            </div>
            <div class="form-group">
              <label class="form-label">Name</label>
              <input v-model.trim="newSymbol.name" type="text" class="form-input" placeholder="Bitcoin / US Dollar" required />
            </div>
          </div>

          <div class="form-group">
            <label class="form-label">Description</label>
            <input v-model.trim="newSymbol.description" type="text" class="form-input" placeholder="Optional description" />
          </div>

          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Current Price</label>
              <input v-model.number="newSymbol.current_price" type="number" min="0.00000001" step="0.00000001" class="form-input" required />
            </div>
            <div class="form-group">
              <label class="form-label">Price Precision</label>
              <input v-model.number="newSymbol.price_precision" type="number" min="0" max="8" class="form-input" required />
            </div>
          </div>

          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Quantity Precision</label>
              <input v-model.number="newSymbol.quantity_precision" type="number" min="0" max="8" class="form-input" required />
            </div>
            <div class="form-group">
              <label class="form-label">Min Quantity</label>
              <input v-model.number="newSymbol.min_quantity" type="number" min="0.00000001" step="0.00000001" class="form-input" required />
            </div>
          </div>

          <div class="form-group inline-check">
            <input id="symbol-active" v-model="newSymbol.is_active" type="checkbox" />
            <label for="symbol-active">Active after creation</label>
          </div>

          <div v-if="symbolError" class="error-message">{{ symbolError }}</div>
          <div v-if="symbolSuccess" class="success-message">{{ symbolSuccess }}</div>

          <button type="submit" class="btn btn-primary" :disabled="loadingSymbols">
            {{ loadingSymbols ? 'Saving...' : 'Create Symbol' }}
          </button>
        </form>
      </div>

      <div class="card">
        <div class="section-header">
          <div>
            <h2 class="card-title">Symbol List</h2>
            <p class="section-caption">Delete unused symbols or mark active contracts inactive.</p>
          </div>
          <button class="btn btn-outline" @click="loadSymbols" :disabled="loadingSymbols">Refresh</button>
        </div>

        <div v-if="symbolsError" class="error-message">{{ symbolsError }}</div>
        <div v-if="adminSymbols.length === 0" class="empty-state">No symbols found</div>

        <div v-else class="table-wrap">
          <table class="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Code</th>
                <th>Price</th>
                <th>Min Qty</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="sym in adminSymbols" :key="sym.symbol_id">
                <td>{{ sym.symbol_id }}</td>
                <td>
                  <div class="primary-cell">{{ sym.symbol_code }}</div>
                  <div class="secondary-cell">{{ sym.name }}</div>
                </td>
                <td>${{ formatNumber(sym.current_price, sym.price_precision || 2) }}</td>
                <td>{{ formatNumber(sym.min_quantity, sym.quantity_precision || 4) }}</td>
                <td>
                  <span class="badge" :class="sym.is_active ? 'badge-success' : 'badge-warning'">
                    {{ sym.is_active ? 'Active' : 'Inactive' }}
                  </span>
                </td>
                <td>
                  <div class="table-actions">
                    <button class="btn btn-sm btn-outline" @click="editSymbol(sym)">Edit</button>
                    <button
                      class="btn btn-sm btn-danger"
                      @click="handleDeleteSymbol(sym)"
                      :disabled="deletingSymbolId === sym.symbol_id"
                    >
                      {{ deletingSymbolId === sym.symbol_id ? 'Deleting...' : 'Delete' }}
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div v-if="editingSymbol" class="card">
        <h2 class="card-title">Edit {{ editingSymbol.symbol_code }}</h2>
        <form @submit.prevent="handleUpdateSymbol" class="stack-form">
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Name</label>
              <input v-model.trim="editingSymbol.name" type="text" class="form-input" required />
            </div>
            <div class="form-group">
              <label class="form-label">Current Price</label>
              <input v-model.number="editingSymbol.current_price" type="number" min="0.00000001" step="0.00000001" class="form-input" required />
            </div>
          </div>

          <div class="form-group">
            <label class="form-label">Description</label>
            <input v-model.trim="editingSymbol.description" type="text" class="form-input" />
          </div>

          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Price Precision</label>
              <input v-model.number="editingSymbol.price_precision" type="number" min="0" max="8" class="form-input" required />
            </div>
            <div class="form-group">
              <label class="form-label">Quantity Precision</label>
              <input v-model.number="editingSymbol.quantity_precision" type="number" min="0" max="8" class="form-input" required />
            </div>
          </div>

          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Min Quantity</label>
              <input v-model.number="editingSymbol.min_quantity" type="number" min="0.00000001" step="0.00000001" class="form-input" required />
            </div>
            <div class="form-group">
              <label class="form-label">Status</label>
              <select v-model="editingSymbol.is_active" class="form-select">
                <option :value="true">Active</option>
                <option :value="false">Inactive</option>
              </select>
            </div>
          </div>

          <div class="form-actions">
            <button type="button" class="btn btn-outline" @click="editingSymbol = null">Cancel</button>
            <button type="submit" class="btn btn-primary" :disabled="loadingSymbols">
              {{ loadingSymbols ? 'Updating...' : 'Update Symbol' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <div v-if="activeTab === 'config'" class="card config-card">
      <h2 class="card-title">System Configuration</h2>
      <form @submit.prevent="handleUpdateConfig" class="stack-form">
        <div class="form-group">
          <label class="form-label">Initial Balance</label>
          <input v-model="configForm.initial_balance" type="number" step="0.01" class="form-input" />
        </div>
        <div class="form-group">
          <label class="form-label">Trade Fee Rate</label>
          <input v-model="configForm.trade_fee_rate" type="number" step="0.0001" class="form-input" />
        </div>
        <div class="form-group">
          <label class="form-label">Leverage Limit</label>
          <input v-model="configForm.leverage_limit" type="number" class="form-input" />
        </div>

        <div v-if="configError" class="error-message">{{ configError }}</div>
        <div v-if="configSuccess" class="success-message">{{ configSuccess }}</div>

        <button type="submit" class="btn btn-primary" :disabled="loadingConfig">
          {{ loadingConfig ? 'Saving...' : 'Update Configuration' }}
        </button>
      </form>
    </div>

    <div v-if="activeTab === 'feeds'" class="admin-grid">
      <div class="card">
        <h2 class="card-title">Data Feeds</h2>
        <div class="form-group">
          <label class="form-label">Symbol</label>
          <select v-model="selectedFeedSymbolId" @change="onFeedSymbolChange" class="form-select">
            <option :value="null" disabled>-- Select a symbol --</option>
            <option v-for="sym in adminSymbols" :key="sym.symbol_id" :value="sym.symbol_id">
              {{ sym.symbol_code }} - {{ sym.name }}
            </option>
          </select>
        </div>

        <div v-if="!selectedFeedSymbolId" class="empty-state">Select a symbol to view its data feeds</div>
        <div v-else-if="loadingFeeds" class="empty-state">Loading feeds...</div>
        <div v-else-if="feedsError" class="error-message">{{ feedsError }}</div>
        <div v-else-if="dataFeeds.length === 0" class="empty-state">No data feeds configured for this symbol</div>

        <div v-else class="table-wrap">
          <table class="table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Interval</th>
                <th>Last Fetch</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="feed in dataFeeds" :key="feed.feed_id">
                <td>
                  <div class="primary-cell">{{ feed.name }}</div>
                  <div class="secondary-cell">{{ feed.url }}</div>
                </td>
                <td>{{ feed.fetch_interval }}s</td>
                <td>{{ feed.last_fetch_at ? formatDate(feed.last_fetch_at) : '-' }}</td>
                <td>
                  <span v-if="!feed.last_fetch_status" class="badge badge-warning">Pending</span>
                  <span v-else-if="feed.last_fetch_status === 'success'" class="badge badge-success">
                    {{ feed.last_fetch_message || 'OK' }}
                  </span>
                  <span v-else class="badge badge-danger">{{ feed.last_fetch_message || 'Error' }}</span>
                </td>
                <td>
                  <div class="table-actions">
                    <button class="btn btn-sm btn-outline" @click="editFeed(feed)">Edit</button>
                    <button class="btn btn-sm btn-outline" @click="handleRefreshFeed(feed)" :disabled="refreshingFeedId === feed.feed_id">
                      {{ refreshingFeedId === feed.feed_id ? '...' : 'Refresh' }}
                    </button>
                    <button class="btn btn-sm btn-danger" @click="handleDeleteFeed(feed)" :disabled="deletingFeedId === feed.feed_id">
                      {{ deletingFeedId === feed.feed_id ? '...' : 'Delete' }}
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <h2 class="card-title">{{ editingFeed ? 'Edit Feed' : 'Create Feed' }}</h2>
        <form @submit.prevent="editingFeed ? handleUpdateFeed() : handleCreateFeed()" class="stack-form">
          <div class="form-group">
            <label class="form-label">Name</label>
            <input v-model="feedForm.name" type="text" class="form-input" placeholder="e.g., CoinGecko BTC" required />
          </div>

          <div class="form-group">
            <label class="form-label">API URL</label>
            <input v-model="feedForm.url" type="url" class="form-input" placeholder="https://api.example.com/price" required />
          </div>

          <div class="form-group">
            <label class="form-label">JSON Path</label>
            <input v-model="feedForm.json_path" type="text" class="form-input" placeholder="e.g., bitcoin.usd" required />
            <p class="form-hint">Dot-notation path to the price value in the JSON response.</p>
          </div>

          <div class="form-row">
            <div class="form-group">
              <label class="form-label">Fetch Interval (seconds)</label>
              <input v-model.number="feedForm.fetch_interval" type="number" min="10" class="form-input" required />
            </div>
            <div class="form-group inline-check" style="align-self: flex-end; padding-bottom: 0.3rem;">
              <input id="feed-active" v-model="feedForm.is_active" type="checkbox" />
              <label for="feed-active">Active</label>
            </div>
          </div>

          <div v-if="feedError" class="error-message">{{ feedError }}</div>
          <div v-if="feedSuccess" class="success-message">{{ feedSuccess }}</div>

          <div class="form-actions">
            <button v-if="editingFeed" type="button" class="btn btn-outline" @click="cancelEditFeed">Cancel</button>
            <button type="submit" class="btn btn-primary" :disabled="loadingFeeds">
              {{ loadingFeeds ? (editingFeed ? 'Updating...' : 'Creating...') : (editingFeed ? 'Update Feed' : 'Create Feed') }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <div v-if="transactionModal.open" class="modal-backdrop" @click.self="closeTransactions">
      <div class="modal-card">
        <div class="section-header">
          <div>
            <h2 class="card-title">Recent Transactions</h2>
            <p class="section-caption">{{ transactionModal.user?.username }}</p>
          </div>
          <button class="btn btn-outline" @click="closeTransactions">Close</button>
        </div>

        <div v-if="transactionModal.loading" class="empty-state">Loading transactions...</div>
        <div v-else-if="transactionModal.error" class="error-message">{{ transactionModal.error }}</div>
        <div v-else-if="transactionModal.items.length === 0" class="empty-state">No transactions found for this user.</div>

        <div v-else class="table-wrap">
          <table class="table">
            <thead>
              <tr>
                <th>Type</th>
                <th>Amount</th>
                <th>Balance After</th>
                <th>Description</th>
                <th>Created At</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="tx in transactionModal.items" :key="tx.transaction_id">
                <td>{{ tx.type }}</td>
                <td :class="tx.amount >= 0 ? 'text-success' : 'text-danger'">
                  {{ tx.amount >= 0 ? '+' : '' }}{{ formatNumber(tx.amount, 2) }}
                </td>
                <td>{{ formatNumber(tx.balance_after, 2) }}</td>
                <td>{{ tx.description || '-' }}</td>
                <td>{{ formatDate(tx.created_at) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { adminApi } from '@/api/admin'

const activeTab = ref('users')

const users = ref([])
const usersError = ref('')
const userError = ref('')
const userSuccess = ref('')
const loadingUsers = ref(false)
const deletingUserId = ref(null)

const newUser = reactive({
  username: '',
  email: '',
  password: '',
  role: 'user',
  initial_balance: null
})

const adminSymbols = ref([])
const symbolsError = ref('')
const symbolError = ref('')
const symbolSuccess = ref('')
const loadingSymbols = ref(false)
const deletingSymbolId = ref(null)
const editingSymbol = ref(null)

const newSymbol = reactive({
  symbol_code: '',
  name: '',
  description: '',
  current_price: 1,
  price_precision: 2,
  quantity_precision: 4,
  min_quantity: 0.0001,
  is_active: true
})

const configForm = reactive({
  initial_balance: '',
  trade_fee_rate: '',
  leverage_limit: ''
})
const configError = ref('')
const configSuccess = ref('')
const loadingConfig = ref(false)

const transactionModal = reactive({
  open: false,
  loading: false,
  error: '',
  user: null,
  items: []
})

// Data Feeds state
const dataFeeds = ref([])
const selectedFeedSymbolId = ref(null)
const feedsError = ref('')
const feedError = ref('')
const feedSuccess = ref('')
const loadingFeeds = ref(false)
const refreshingFeedId = ref(null)
const deletingFeedId = ref(null)
const editingFeed = ref(null)

const feedForm = reactive({
  name: '',
  url: '',
  json_path: '',
  fetch_interval: 60,
  is_active: true,
})

function resetFeedForm() {
  feedForm.name = ''
  feedForm.url = ''
  feedForm.json_path = ''
  feedForm.fetch_interval = 60
  feedForm.is_active = true
}

function feedFormFromData(data) {
  feedForm.name = data.name
  feedForm.url = data.url
  feedForm.json_path = data.json_path
  feedForm.fetch_interval = data.fetch_interval
  feedForm.is_active = Boolean(data.is_active)
}

onMounted(async () => {
  await Promise.all([loadUsers(), loadSymbols(), loadConfig()])
})

function resetNewUser() {
  newUser.username = ''
  newUser.email = ''
  newUser.password = ''
  newUser.role = 'user'
  newUser.initial_balance = null
}

function resetNewSymbol() {
  newSymbol.symbol_code = ''
  newSymbol.name = ''
  newSymbol.description = ''
  newSymbol.current_price = 1
  newSymbol.price_precision = 2
  newSymbol.quantity_precision = 4
  newSymbol.min_quantity = 0.0001
  newSymbol.is_active = true
}

function normalizeError(error, fallback) {
  const detail = error.response?.data?.detail
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((item) => item?.msg || item?.message).filter(Boolean).join('; ') || fallback
  }
  return fallback
}

function formatNumber(value, digits = 2) {
  return Number(value || 0).toFixed(digits)
}

function formatBalance(value) {
  return formatNumber(value, 2)
}

function formatDate(dateStr) {
  return new Date(dateStr).toLocaleString()
}

async function loadUsers() {
  usersError.value = ''
  loadingUsers.value = true
  try {
    const response = await adminApi.getUsers()
    users.value = response.data
  } catch (error) {
    usersError.value = normalizeError(error, 'Failed to load users')
  } finally {
    loadingUsers.value = false
  }
}

async function loadSymbols() {
  symbolsError.value = ''
  loadingSymbols.value = true
  try {
    const response = await adminApi.getSymbols()
    adminSymbols.value = response.data
  } catch (error) {
    symbolsError.value = normalizeError(error, 'Failed to load symbols')
  } finally {
    loadingSymbols.value = false
  }
}

async function loadConfig() {
  loadingConfig.value = true
  configError.value = ''
  try {
    const [initialBalance, feeRate, leverageLimit] = await Promise.all([
      adminApi.getConfig('initial_balance'),
      adminApi.getConfig('trade_fee_rate'),
      adminApi.getConfig('leverage_limit')
    ])
    configForm.initial_balance = initialBalance.data.config_value
    configForm.trade_fee_rate = feeRate.data.config_value
    configForm.leverage_limit = leverageLimit.data.config_value
  } catch (error) {
    configError.value = normalizeError(error, 'Failed to load configuration')
  } finally {
    loadingConfig.value = false
  }
}

async function handleCreateUser() {
  userError.value = ''
  userSuccess.value = ''
  loadingUsers.value = true

  try {
    await adminApi.createUser({
      username: newUser.username,
      email: newUser.email || null,
      password: newUser.password,
      role: newUser.role,
      initial_balance: newUser.initial_balance === null || newUser.initial_balance === '' ? null : Number(newUser.initial_balance)
    })
    userSuccess.value = 'User created successfully.'
    resetNewUser()
    await loadUsers()
  } catch (error) {
    userError.value = normalizeError(error, 'Failed to create user')
  } finally {
    loadingUsers.value = false
  }
}

async function handleDeleteUser(user) {
  if (!window.confirm(`Delete user "${user.username}"? This will remove the account and related trading data.`)) {
    return
  }

  deletingUserId.value = user.user_id
  userError.value = ''
  userSuccess.value = ''
  try {
    const response = await adminApi.deleteUser(user.user_id)
    userSuccess.value = response.data?.message || `User "${user.username}" deleted successfully.`
    users.value = users.value.filter((item) => item.user_id !== user.user_id)
    if (transactionModal.user?.user_id === user.user_id) {
      closeTransactions()
    }
    await loadUsers()
  } catch (error) {
    userError.value = normalizeError(error, 'Failed to delete user')
  } finally {
    deletingUserId.value = null
  }
}

async function handleViewTransactions(user) {
  transactionModal.open = true
  transactionModal.loading = true
  transactionModal.error = ''
  transactionModal.user = user
  transactionModal.items = []

  try {
    const response = await adminApi.getUserTransactions(user.user_id)
    transactionModal.items = response.data
  } catch (error) {
    transactionModal.error = normalizeError(error, 'Failed to load transactions')
  } finally {
    transactionModal.loading = false
  }
}

function closeTransactions() {
  transactionModal.open = false
  transactionModal.loading = false
  transactionModal.error = ''
  transactionModal.user = null
  transactionModal.items = []
}

function editSymbol(symbol) {
  editingSymbol.value = {
    symbol_id: symbol.symbol_id,
    symbol_code: symbol.symbol_code,
    name: symbol.name,
    description: symbol.description || '',
    current_price: Number(symbol.current_price),
    price_precision: symbol.price_precision,
    quantity_precision: symbol.quantity_precision,
    min_quantity: Number(symbol.min_quantity),
    is_active: Boolean(symbol.is_active)
  }
}

async function handleCreateSymbol() {
  symbolError.value = ''
  symbolSuccess.value = ''
  loadingSymbols.value = true

  try {
    await adminApi.createSymbol({
      symbol_code: newSymbol.symbol_code,
      name: newSymbol.name,
      description: newSymbol.description || null,
      current_price: Number(newSymbol.current_price),
      price_precision: Number(newSymbol.price_precision),
      quantity_precision: Number(newSymbol.quantity_precision),
      min_quantity: Number(newSymbol.min_quantity),
      is_active: newSymbol.is_active
    })
    symbolSuccess.value = 'Symbol created successfully.'
    resetNewSymbol()
    await loadSymbols()
  } catch (error) {
    symbolError.value = normalizeError(error, 'Failed to create symbol')
  } finally {
    loadingSymbols.value = false
  }
}

async function handleUpdateSymbol() {
  if (!editingSymbol.value) {
    return
  }

  symbolError.value = ''
  symbolSuccess.value = ''
  loadingSymbols.value = true

  try {
    await adminApi.updateSymbol(editingSymbol.value.symbol_id, {
      name: editingSymbol.value.name,
      description: editingSymbol.value.description || null,
      current_price: Number(editingSymbol.value.current_price),
      price_precision: Number(editingSymbol.value.price_precision),
      quantity_precision: Number(editingSymbol.value.quantity_precision),
      min_quantity: Number(editingSymbol.value.min_quantity),
      is_active: editingSymbol.value.is_active
    })
    symbolSuccess.value = `Symbol "${editingSymbol.value.symbol_code}" updated successfully.`
    editingSymbol.value = null
    await loadSymbols()
  } catch (error) {
    symbolError.value = normalizeError(error, 'Failed to update symbol')
  } finally {
    loadingSymbols.value = false
  }
}

async function handleDeleteSymbol(symbol) {
  if (!window.confirm(`Delete symbol "${symbol.symbol_code}"? Symbols with trading history cannot be deleted.`)) {
    return
  }

  deletingSymbolId.value = symbol.symbol_id
  symbolError.value = ''
  symbolSuccess.value = ''
  try {
    const response = await adminApi.deleteSymbol(symbol.symbol_id)
    symbolSuccess.value = response.data?.message || `Symbol "${symbol.symbol_code}" deleted successfully.`
    if (editingSymbol.value?.symbol_id === symbol.symbol_id) {
      editingSymbol.value = null
    }
    await loadSymbols()
  } catch (error) {
    symbolError.value = normalizeError(error, 'Failed to delete symbol')
  } finally {
    deletingSymbolId.value = null
  }
}

async function handleUpdateConfig() {
  configError.value = ''
  configSuccess.value = ''
  loadingConfig.value = true

  try {
    await Promise.all([
      adminApi.updateConfig('initial_balance', { config_value: String(configForm.initial_balance) }),
      adminApi.updateConfig('trade_fee_rate', { config_value: String(configForm.trade_fee_rate) }),
      adminApi.updateConfig('leverage_limit', { config_value: String(configForm.leverage_limit) })
    ])
    configSuccess.value = 'Configuration updated successfully.'
  } catch (error) {
    configError.value = normalizeError(error, 'Failed to update configuration')
  } finally {
    loadingConfig.value = false
  }
}

// --- Data Feeds ---

async function loadDataFeeds(symbolId) {
  if (!symbolId) {
    dataFeeds.value = []
    return
  }
  feedsError.value = ''
  loadingFeeds.value = true
  try {
    const response = await adminApi.getDataFeeds(symbolId)
    dataFeeds.value = response.data
  } catch (error) {
    feedsError.value = normalizeError(error, 'Failed to load data feeds')
  } finally {
    loadingFeeds.value = false
  }
}

function onFeedSymbolChange() {
  editingFeed.value = null
  resetFeedForm()
  loadDataFeeds(selectedFeedSymbolId.value)
}

async function handleCreateFeed() {
  feedError.value = ''
  feedSuccess.value = ''
  loadingFeeds.value = true
  try {
    await adminApi.createDataFeed(selectedFeedSymbolId.value, {
      name: feedForm.name,
      url: feedForm.url,
      json_path: feedForm.json_path,
      fetch_interval: Number(feedForm.fetch_interval),
      is_active: feedForm.is_active,
    })
    feedSuccess.value = 'Data feed created successfully.'
    resetFeedForm()
    await loadDataFeeds(selectedFeedSymbolId.value)
  } catch (error) {
    feedError.value = normalizeError(error, 'Failed to create data feed')
  } finally {
    loadingFeeds.value = false
  }
}

async function handleUpdateFeed() {
  if (!editingFeed.value) return
  feedError.value = ''
  feedSuccess.value = ''
  loadingFeeds.value = true
  try {
    await adminApi.updateDataFeed(editingFeed.value.feed_id, {
      name: feedForm.name,
      url: feedForm.url,
      json_path: feedForm.json_path,
      fetch_interval: Number(feedForm.fetch_interval),
      is_active: feedForm.is_active,
    })
    feedSuccess.value = 'Data feed updated successfully.'
    const symbolId = selectedFeedSymbolId.value
    editingFeed.value = null
    resetFeedForm()
    await loadDataFeeds(symbolId)
  } catch (error) {
    feedError.value = normalizeError(error, 'Failed to update data feed')
  } finally {
    loadingFeeds.value = false
  }
}

async function handleDeleteFeed(feed) {
  if (!window.confirm(`Delete data feed "${feed.name}"?`)) return
  deletingFeedId.value = feed.feed_id
  feedError.value = ''
  feedSuccess.value = ''
  try {
    await adminApi.deleteDataFeed(feed.feed_id)
    feedSuccess.value = 'Data feed deleted successfully.'
    await loadDataFeeds(selectedFeedSymbolId.value)
  } catch (error) {
    feedError.value = normalizeError(error, 'Failed to delete data feed')
  } finally {
    deletingFeedId.value = null
  }
}

async function handleRefreshFeed(feed) {
  refreshingFeedId.value = feed.feed_id
  feedError.value = ''
  feedSuccess.value = ''
  try {
    const response = await adminApi.refreshDataFeed(feed.feed_id)
    feedSuccess.value = response.data?.message || 'Feed refreshed.'
    await loadDataFeeds(selectedFeedSymbolId.value)
  } catch (error) {
    feedError.value = normalizeError(error, 'Refresh failed')
  } finally {
    refreshingFeedId.value = null
  }
}

function editFeed(feed) {
  editingFeed.value = { feed_id: feed.feed_id }
  feedFormFromData(feed)
}

function cancelEditFeed() {
  editingFeed.value = null
  resetFeedForm()
}
</script>

<style scoped>
.admin-page {
  padding-top: 2rem;
  padding-bottom: 3rem;
}

.admin-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.page-title {
  font-size: 1.875rem;
  font-weight: 700;
  margin-bottom: 0.35rem;
}

.page-subtitle {
  color: var(--text-secondary);
  max-width: 50rem;
}

.header-stats {
  display: flex;
  gap: 0.75rem;
}

.stat-pill {
  min-width: 7rem;
  padding: 0.85rem 1rem;
  border-radius: 0.85rem;
  background: linear-gradient(135deg, #111827, #1f2937);
  color: white;
}

.stat-label {
  display: block;
  font-size: 0.75rem;
  color: rgba(255, 255, 255, 0.7);
  margin-bottom: 0.15rem;
}

.admin-tabs {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1.5rem;
  flex-wrap: wrap;
}

.tab-btn {
  padding: 0.75rem 1.25rem;
  border: none;
  background-color: var(--card-bg);
  color: var(--text-secondary);
  font-weight: 600;
  cursor: pointer;
  border-radius: 999px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
  transition: all 0.2s ease;
}

.tab-btn.active {
  background-color: var(--primary-color);
  color: white;
}

.admin-grid {
  display: grid;
  grid-template-columns: minmax(18rem, 24rem) minmax(0, 1fr);
  gap: 1.25rem;
  align-items: start;
}

.config-card {
  max-width: 34rem;
}

.stack-form {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.form-row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
}

.inline-check {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  margin-bottom: 0;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
  margin-bottom: 1rem;
}

.section-caption {
  color: var(--text-secondary);
  font-size: 0.875rem;
}

.table-wrap {
  overflow-x: auto;
}

.primary-cell {
  font-weight: 600;
}

.secondary-cell {
  color: var(--text-secondary);
  font-size: 0.82rem;
  margin-top: 0.1rem;
}

.table-actions {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: var(--text-secondary);
  border: 1px dashed var(--border-color);
  border-radius: 0.75rem;
}

.error-message {
  color: var(--danger-color);
  font-size: 0.875rem;
  padding: 0.7rem 0.85rem;
  background-color: #fee2e2;
  border-radius: 0.6rem;
}

.success-message {
  color: var(--success-color);
  font-size: 0.875rem;
  padding: 0.7rem 0.85rem;
  background-color: #d1fae5;
  border-radius: 0.6rem;
}

.btn-sm {
  padding: 0.35rem 0.75rem;
  font-size: 0.75rem;
}

.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 1.5rem;
  z-index: 20;
}

.modal-card {
  width: min(72rem, 100%);
  max-height: 85vh;
  overflow: auto;
  background: white;
  border-radius: 1rem;
  padding: 1.5rem;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.2);
}

@media (max-width: 960px) {
  .admin-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .admin-header {
    flex-direction: column;
  }

  .header-stats {
    width: 100%;
  }

  .stat-pill {
    flex: 1;
  }

  .form-row {
    grid-template-columns: 1fr;
  }

  .section-header {
    flex-direction: column;
  }
}
</style>
