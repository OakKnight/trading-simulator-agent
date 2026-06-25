import { defineStore } from 'pinia'
import { ref } from 'vue'
import { tradingApi } from '@/api/trading'
import { accountApi } from '@/api/account'

export const useTradingStore = defineStore('trading', () => {
  const symbols = ref([])
  const positions = ref([])
  const orders = ref([])
  const balance = ref(null)
  const transactions = ref([])
  const loading = ref(false)

  async function fetchSymbols() {
    loading.value = true
    try {
      const response = await tradingApi.getSymbols()
      symbols.value = response.data
    } catch (error) {
      console.error('Failed to fetch symbols:', error)
    } finally {
      loading.value = false
    }
  }

  async function fetchPositions() {
    loading.value = true
    try {
      const response = await tradingApi.getPositions()
      positions.value = response.data
    } catch (error) {
      console.error('Failed to fetch positions:', error)
    } finally {
      loading.value = false
    }
  }

  async function fetchOrders() {
    loading.value = true
    try {
      const response = await tradingApi.getOrders()
      orders.value = response.data
    } catch (error) {
      console.error('Failed to fetch orders:', error)
    } finally {
      loading.value = false
    }
  }

  async function fetchBalance() {
    try {
      const response = await accountApi.getBalance()
      balance.value = response.data
    } catch (error) {
      console.error('Failed to fetch balance:', error)
    }
  }

  async function fetchTransactions() {
    try {
      const response = await accountApi.getTransactions()
      transactions.value = response.data
    } catch (error) {
      console.error('Failed to fetch transactions:', error)
    }
  }

  async function openPosition(data) {
    const response = await tradingApi.openPosition(data)
    await fetchPositions()
    await fetchBalance()
    await fetchOrders()
    return response.data
  }

  async function closePosition(symbolId, direction, quantity = null) {
    const response = await tradingApi.closePosition(symbolId, { direction, quantity })
    await fetchPositions()
    await fetchBalance()
    await fetchOrders()
    return response.data
  }

  async function deposit(amount, description = '') {
    const response = await accountApi.deposit({ amount, description })
    await fetchBalance()
    await fetchTransactions()
    return response.data
  }

  async function withdraw(amount, description = '') {
    const response = await accountApi.withdraw({ amount, description })
    await fetchBalance()
    await fetchTransactions()
    return response.data
  }

  return {
    symbols,
    positions,
    orders,
    balance,
    transactions,
    loading,
    fetchSymbols,
    fetchPositions,
    fetchOrders,
    fetchBalance,
    fetchTransactions,
    openPosition,
    closePosition,
    deposit,
    withdraw
  }
})
