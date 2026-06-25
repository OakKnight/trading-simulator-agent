<template>
  <div class="container">
    <h1 class="page-title">Trading</h1>

    <div class="trading-grid">
      <div class="card">
        <h2 class="card-title">Open Position</h2>
        <form @submit.prevent="handleOpenPosition" class="trade-form">
          <div class="form-group">
            <label class="form-label">Symbol</label>
            <select v-model="openForm.symbol_id" class="form-select" required>
              <option value="">Select a symbol</option>
              <option v-for="sym in symbols" :key="sym.symbol_id" :value="sym.symbol_id">
                {{ sym.symbol_code }} - {{ sym.name }}
              </option>
            </select>
          </div>

          <div class="form-group">
            <label class="form-label">Direction</label>
            <div class="direction-buttons">
              <button
                type="button"
                class="btn"
                :class="openForm.side === 'BUY' ? 'btn-success' : 'btn-outline'"
                @click="openForm.side = 'BUY'"
              >
                Long (Buy)
              </button>
              <button
                type="button"
                class="btn"
                :class="openForm.side === 'SELL' ? 'btn-danger' : 'btn-outline'"
                @click="openForm.side = 'SELL'"
              >
                Short (Sell)
              </button>
            </div>
          </div>

          <div class="form-group">
            <label class="form-label">Quantity</label>
            <input
              v-model.number="openForm.quantity"
              type="number"
              step="0.0001"
              min="0.0001"
              class="form-input"
              placeholder="Enter quantity"
              required
            />
          </div>

          <div v-if="selectedSymbol" class="trade-info">
            <p>Current Price: <strong>${{ formatNumber(selectedSymbol.current_price) }}</strong></p>
            <p>Estimated Cost: <strong>${{ formatNumber(estimatedCost) }}</strong></p>
            <p>Fee (0.1%): <strong>${{ formatNumber(estimatedFee) }}</strong></p>
          </div>

          <div v-if="openError" class="error-message">{{ openError }}</div>
          <div v-if="openSuccess" class="success-message">{{ openSuccess }}</div>

          <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
            {{ loading ? 'Opening Position...' : 'Open Position' }}
          </button>
        </form>
      </div>

      <div class="card">
        <h2 class="card-title">Close Position</h2>
        <div v-if="positions.length === 0" class="empty-state">
          No open positions to close
        </div>
        <div v-else class="positions-list">
          <div v-for="pos in positions" :key="pos.position_id" class="position-item">
            <div class="position-info">
              <span class="badge" :class="pos.direction === 'LONG' ? 'badge-success' : 'badge-danger'">
                {{ pos.direction }}
              </span>
              <strong>{{ pos.symbol_code }}</strong>
              <span>{{ formatNumber(pos.quantity) }}</span>
              <span :class="getPnLClass(pos.unrealized_pnl)">
                P&L: ${{ formatNumber(pos.unrealized_pnl) }}
              </span>
            </div>
            <button @click="handleClosePosition(pos)" class="btn btn-danger btn-sm">
              Close
            </button>
          </div>
        </div>
      </div>

      <div class="card market-prices">
        <h2 class="card-title">Market Prices</h2>
        <div v-if="symbols.length === 0" class="empty-state">
          No symbols available
        </div>
        <table v-else class="table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Price</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="sym in symbols" :key="sym.symbol_id">
              <td>{{ sym.symbol_code }}</td>
              <td><strong>${{ formatNumber(sym.current_price) }}</strong></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useTradingStore } from '@/stores/trading'

const tradingStore = useTradingStore()

const symbols = computed(() => tradingStore.symbols)
const positions = computed(() => tradingStore.positions)

const openForm = ref({
  symbol_id: '',
  side: 'BUY',
  quantity: null
})

const loading = ref(false)
const openError = ref('')
const openSuccess = ref('')

onMounted(async () => {
  await tradingStore.fetchSymbols()
  await tradingStore.fetchPositions()
})

const selectedSymbol = computed(() => {
  return symbols.value.find(s => s.symbol_id === openForm.value.symbol_id)
})

const estimatedCost = computed(() => {
  if (!selectedSymbol.value || !openForm.value.quantity) return 0
  return selectedSymbol.value.current_price * openForm.value.quantity
})

const estimatedFee = computed(() => {
  return estimatedCost.value * 0.001
})

function formatNumber(num) {
  return parseFloat(num || 0).toFixed(2)
}

function getPnLClass(pnl) {
  if (pnl > 0) return 'text-success'
  if (pnl < 0) return 'text-danger'
  return ''
}

async function handleOpenPosition() {
  openError.value = ''
  openSuccess.value = ''
  loading.value = true

  try {
    await tradingStore.openPosition({
      symbol_id: openForm.value.symbol_id,
      side: openForm.value.side,
      position_effect: 'OPEN',
      quantity: openForm.value.quantity
    })

    openSuccess.value = 'Position opened successfully!'
    openForm.value = { symbol_id: '', side: 'BUY', quantity: null }

    setTimeout(() => {
      openSuccess.value = ''
    }, 3000)
  } catch (error) {
    openError.value = error.response?.data?.detail || 'Failed to open position'
  } finally {
    loading.value = false
  }
}

async function handleClosePosition(pos) {
  if (confirm(`Close ${pos.symbol_code} ${pos.direction} position?`)) {
    try {
      await tradingStore.closePosition(pos.symbol_id, pos.direction, pos.quantity)
    } catch (error) {
      alert(error.response?.data?.detail || 'Failed to close position')
    }
  }
}
</script>

<style scoped>
.page-title {
  font-size: 1.875rem;
  font-weight: 700;
  margin-bottom: 1.5rem;
}

.trading-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.5rem;
}

.trade-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.direction-buttons {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.5rem;
}

.direction-buttons .btn {
  width: 100%;
}

.trade-info {
  background-color: var(--bg-color);
  padding: 1rem;
  border-radius: 0.375rem;
  font-size: 0.875rem;
}

.trade-info p {
  margin-bottom: 0.25rem;
}

.btn-block {
  width: 100%;
  padding: 0.75rem;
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

.positions-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.position-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.75rem;
  background-color: var(--bg-color);
  border-radius: 0.375rem;
}

.position-info {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  font-size: 0.875rem;
}

.market-prices {
  grid-column: span 2;
}

.btn-sm {
  padding: 0.25rem 0.75rem;
  font-size: 0.75rem;
}

@media (max-width: 768px) {
  .trading-grid {
    grid-template-columns: 1fr;
  }

  .market-prices {
    grid-column: span 1;
  }
}
</style>
