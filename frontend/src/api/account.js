import api from './index'

export const accountApi = {
  getBalance() {
    return api.get('/account/balance')
  },

  deposit(data) {
    return api.post('/account/deposit', data)
  },

  withdraw(data) {
    return api.post('/account/withdraw', data)
  },

  getTransactions() {
    return api.get('/account/transactions')
  }
}

export default accountApi
