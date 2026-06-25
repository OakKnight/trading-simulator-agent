import api from './index'

export const authApi = {
  register(data) {
    return api.post('/auth/register', data)
  },

  login(username, password) {
    const formData = new URLSearchParams()
    formData.append('username', username)
    formData.append('password', password)

    return api.post('/auth/login', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded'
      }
    })
  },

  getCurrentUser() {
    return api.get('/auth/me')
  }
}

export default authApi
