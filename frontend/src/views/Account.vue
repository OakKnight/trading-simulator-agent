<template>
  <div class="container">
    <h1 class="page-title">Account</h1>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">Available Balance</div>
        <div class="stat-value">${{ formatNumber(balance?.balance || 0) }}</div>
        <div class="stat-currency">{{ balance?.currency || 'USD' }}</div>
      </div>
    </div>

    <div class="account-grid">
      <div class="card">
        <h2 class="card-title">Deposit / Withdraw</h2>
        <div class="action-tabs">
          <button
            class="tab-btn"
            :class="{ active: activeTab === 'deposit' }"
            @click="activeTab = 'deposit'"
          >
            Deposit
          </button>
          <button
            class="tab-btn"
            :class="{ active: activeTab === 'withdraw' }"
            @click="activeTab = 'withdraw'"
          >
            Withdraw
          </button>
        </div>

        <form @submit.prevent="handleSubmit" class="action-form">
          <div class="form-group">
            <label class="form-label">Amount</label>
            <input
              v-model.number="amount"
              type="number"
              step="0.01"
              min="0.01"
              class="form-input"
              placeholder="Enter amount"
              required
            />
          </div>

          <div class="form-group">
            <label class="form-label">Description (Optional)</label>
            <input
              v-model="description"
              type="text"
              class="form-input"
              :placeholder="activeTab === 'deposit' ? 'Deposit description' : 'Withdraw description'"
            />
          </div>

          <div v-if="error" class="error-message">{{ error }}</div>
          <div v-if="success" class="success-message">{{ success }}</div>

          <button type="submit" class="btn btn-block" :disabled="loading"
            :class="activeTab === 'deposit' ? 'btn-success' : 'btn-danger'">
            {{ loading ? 'Processing...' : (activeTab === 'deposit' ? 'Deposit' : 'Withdraw') }}
          </button>
        </form>
      </div>

      <div class="card">
        <h2 class="card-title">Transaction History</h2>
        <div v-if="transactions.length === 0" class="empty-state">
          No transactions yet
        </div>
        <table v-else class="table">
          <thead>
            <tr>
              <th>Type</th>
              <th>Amount</th>
              <th>Balance</th>
              <th>Description</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="tx in transactions" :key="tx.transaction_id">
              <td>
                <span class="badge" :class="getTransactionBadgeClass(tx.type)">
                  {{ formatTransactionType(tx.type) }}
                </span>
              </td>
              <td :class="tx.amount > 0 ? 'text-success' : 'text-danger'">
                {{ tx.amount > 0 ? '+' : '' }}{{ formatNumber(tx.amount) }}
              </td>
              <td>${{ formatNumber(tx.balance_after) }}</td>
              <td class="text-muted">{{ tx.description || '-' }}</td>
              <td>{{ formatDate(tx.created_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useTradingStore } from '@/stores/trading'

const tradingStore = useTradingStore()

const balance = computed(() => tradingStore.balance)
const transactions = computed(() => tradingStore.transactions)

import { computed } from 'vue'

const activeTab = ref('deposit')
const amount = ref(null)
const description = ref('')
const error = ref('')
const success = ref('')
const loading = ref(false)

onMounted(async () => {
  await tradingStore.fetchBalance()
  await tradingStore.fetchTransactions()
})

function formatNumber(num) {
  return parseFloat(num || 0).toFixed(2)
}

function formatDate(dateStr) {
  return new Date(dateStr).toLocaleString()
}

function formatTransactionType(type) {
  const types = {
    'DEPOSIT': 'Deposit',
    'WITHDRAW': 'Withdraw',
    'TRADE_PROFIT': 'Profit',
    'TRADE_LOSS': 'Loss',
    'FEE': 'Fee'
  }
  return types[type] || type
}

function getTransactionBadgeClass(type) {
  const classes = {
    'DEPOSIT': 'badge-success',
    'WITHDRAW': 'badge-warning',
    'TRADE_PROFIT': 'badge-success',
    'TRADE_LOSS': 'badge-danger',
    'FEE': 'badge-warning'
  }
  return classes[type] || ''
}

async function handleSubmit() {
  error.value = ''
  success.value = ''
  loading.value = true

  try {
    if (activeTab.value === 'deposit') {
      await tradingStore.deposit(amount.value, description.value)
      success.value = `Successfully deposited $${amount.value}`
    } else {
      await tradingStore.withdraw(amount.value, description.value)
      success.value = `Successfully withdrew $${amount.value}`
    }

    amount.value = null
    description.value = ''

    setTimeout(() => {
      success.value = ''
    }, 3000)
  } catch (err) {
    error.value = err.response?.data?.detail || `Failed to ${activeTab.value}`
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.page-title {
  font-size: 1.875rem;
  font-weight: 700;
  margin-bottom: 1.5rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.stat-card {
  background-color: var(--card-bg);
  border-radius: 0.5rem;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
  padding: 1.5rem;
}

.stat-label {
  font-size: 0.875rem;
  color: var(--text-secondary);
  margin-bottom: 0.5rem;
}

.stat-value {
  font-size: 2rem;
  font-weight: 700;
  color: var(--text-primary);
}

.account-grid {
  display: grid;
  grid-template-columns: 1fr 2fr;
  gap: 1.5rem;
}

.action-tabs {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1.5rem;
}

.tab-btn {
  flex: 1;
  padding: 0.75rem;
  border: none;
  background-color: var(--bg-color);
  color: var(--text-secondary);
  font-weight: 500;
  cursor: pointer;
  border-radius: 0.375rem;
  transition: all 0.2s;
}

.tab-btn.active {
  background-color: var(--primary-color);
  color: white;
}

.action-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.btn-block {
  width: 100%;
  padding: 0.75rem;
  color: white;
}

.error-message {
  color: var(--danger-color);
  font-size: 0.875rem;
  text-align: center;
  padding: 0.5rem;
  background-color: #fee2e2;
  border-radius: 0.375rem;
}

.success-message {
  color: var(--success-color);
  font-size: 0.875rem;
  text-align: center;
  padding: 0.5rem;
  background-color: #d1fae5;
  border-radius: 0.375rem;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: var(--text-secondary);
}

@media (max-width: 768px) {
  .stats-grid,
  .account-grid {
    grid-template-columns: 1fr;
  }
}
</style>
