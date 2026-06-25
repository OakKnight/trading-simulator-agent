import api from './index'

export const adminApi = {
  getUsers() {
    return api.get('/admin/users')
  },

  createUser(data) {
    return api.post('/admin/users', data)
  },

  deleteUser(userId) {
    return api.delete(`/admin/users/${userId}`)
  },

  getUserTransactions(userId) {
    return api.get(`/admin/users/${userId}/transactions`)
  },

  getSymbols() {
    return api.get('/admin/symbols')
  },

  createSymbol(data) {
    return api.post('/admin/symbols', data)
  },

  updateSymbol(symbolId, data) {
    return api.put(`/admin/symbols/${symbolId}`, data)
  },

  deleteSymbol(symbolId) {
    return api.delete(`/admin/symbols/${symbolId}`)
  },

  getConfig(key) {
    return api.get(`/admin/config/${key}`)
  },

  updateConfig(key, data) {
    return api.put(`/admin/config/${key}`, data)
  },

  adminRegister(data) {
    return api.post('/auth/admin/register', data)
  },

  getAllDataFeeds() {
    return api.get('/admin/data-feeds')
  },

  getDataFeeds(symbolId) {
    return api.get(`/admin/symbols/${symbolId}/data-feeds`)
  },

  createDataFeed(symbolId, data) {
    return api.post(`/admin/symbols/${symbolId}/data-feeds`, data)
  },

  updateDataFeed(feedId, data) {
    return api.put(`/admin/data-feeds/${feedId}`, data)
  },

  deleteDataFeed(feedId) {
    return api.delete(`/admin/data-feeds/${feedId}`)
  },

  refreshDataFeed(feedId) {
    return api.post(`/admin/data-feeds/${feedId}/refresh`)
  }
}

export default adminApi
