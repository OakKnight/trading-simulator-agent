import api from './index'

export const tradingApi = {
  getSymbols() {
    return api.get('/trading/symbols')
  },

  getPositions() {
    return api.get('/trading/positions')
  },

  getOrders() {
    return api.get('/trading/orders')
  },

  openPosition(data) {
    return api.post('/trading/open', data)
  },

  closePosition(symbolId, data = {}) {
    return api.post(`/trading/close/${symbolId}`, data)
  }
}

export default tradingApi
