<template>
  <div class="container">
    <h1 class="page-title">Dashboard</h1>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">Account Balance</div>
        <div class="stat-value">${{ formatNumber(balance?.balance || 0) }}</div>
        <div class="stat-currency">{{ balance?.currency || 'USD' }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Total Positions</div>
        <div class="stat-value">{{ positions.length }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Available Symbols</div>
        <div class="stat-value">{{ symbols.length }}</div>
      </div>
    </div>

    <div class="dashboard-grid">
      <div class="card">
        <h2 class="card-title">My Positions</h2>
        <div v-if="positions.length === 0" class="empty-state">
          No open positions
        </div>
        <table v-else class="table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Direction</th>
              <th>Quantity</th>
              <th>Entry Price</th>
              <th>Current Price</th>
              <th>P&L</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="pos in positions" :key="pos.position_id">
              <td>{{ pos.symbol_code }}</td>
              <td>
                <span class="badge" :class="pos.direction === 'LONG' ? 'badge-success' : 'badge-danger'">
                  {{ pos.direction }}
                </span>
              </td>
              <td>{{ formatNumber(pos.quantity) }}</td>
              <td>${{ formatNumber(pos.avg_entry_price) }}</td>
              <td>${{ formatNumber(pos.current_price) }}</td>
              <td :class="getPnLClass(pos.unrealized_pnl)">
                {{ formatNumber(pos.unrealized_pnl) }}
              </td>
              <td>
                <button @click="closePosition(pos)" class="btn btn-sm btn-danger">
                  Close
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h2 class="card-title">Available Symbols</h2>
        <div v-if="symbols.length === 0" class="empty-state">
          No symbols available
        </div>
        <table v-else class="table">
          <thead>
            <tr>
              <th>Code</th>
              <th>Name</th>
              <th>Price</th>
              <th>Min Qty</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="sym in symbols" :key="sym.symbol_id">
              <td>{{ sym.symbol_code }}</td>
              <td>{{ sym.name }}</td>
              <td>${{ formatNumber(sym.current_price) }}</td>
              <td>{{ formatNumber(sym.min_quantity) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="card mt-4">
      <h2 class="card-title">Recent Orders</h2>
      <div v-if="orders.length === 0" class="empty-state">
        No recent orders
      </div>
      <table v-else class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>Symbol</th>
            <th>Type</th>
            <th>Side</th>
            <th>Quantity</th>
            <th>Price</th>
            <th>Status</th>
            <th>Time</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="order in orders.slice(0, 10)" :key="order.order_id">
            <td>#{{ order.order_id }}</td>
            <td>{{ order.symbol_code }}</td>
            <td>{{ order.order_type }}</td>
            <td>
              <span class="badge" :class="order.side === 'BUY' ? 'badge-success' : 'badge-danger'">
                {{ order.side }}
              </span>
            </td>
            <td>{{ formatNumber(order.quantity) }}</td>
            <td>${{ formatNumber(order.price) }}</td>
            <td>
              <span class="badge badge-success">{{ order.status }}</span>
            </td>
            <td>{{ formatDate(order.created_at) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, computed } from 'vue'
import { useTradingStore } from '@/stores/trading'

const tradingStore = useTradingStore()

const balance = computed(() => tradingStore.balance)
const positions = computed(() => tradingStore.positions)
const symbols = computed(() => tradingStore.symbols)
const orders = computed(() => tradingStore.orders)

onMounted(async () => {
  await Promise.all([
    tradingStore.fetchBalance(),
    tradingStore.fetchPositions(),
    tradingStore.fetchSymbols(),
    tradingStore.fetchOrders()
  ])
})

function formatNumber(num) {
  return parseFloat(num || 0).toFixed(2)
}

function getPnLClass(pnl) {
  if (pnl > 0) return 'text-success'
  if (pnl < 0) return 'text-danger'
  return ''
}

function formatDate(dateStr) {
  return new Date(dateStr).toLocaleString()
}

async function closePosition(pos) {
  if (confirm(`Close ${pos.symbol_code} ${pos.direction} position?`)) {
    await tradingStore.closePosition(pos.symbol_id, pos.direction, pos.quantity)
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

.stat-currency {
  font-size: 0.875rem;
  color: var(--text-secondary);
  margin-top: 0.25rem;
}

.dashboard-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1.5rem;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: var(--text-secondary);
}

.btn-sm {
  padding: 0.25rem 0.75rem;
  font-size: 0.75rem;
}

@media (max-width: 768px) {
  .stats-grid,
  .dashboard-grid {
    grid-template-columns: 1fr;
  }
}
</style>
