<template>
  <div id="app">
    <nav v-if="authStore.isAuthenticated" class="navbar">
      <div class="container navbar-content">
        <router-link to="/dashboard" class="navbar-brand">Trading Simulator</router-link>
        <div class="navbar-menu">
          <router-link to="/dashboard" class="navbar-item">Dashboard</router-link>
          <router-link to="/trading" class="navbar-item">Trading</router-link>
          <router-link to="/account" class="navbar-item">Account</router-link>
          <router-link v-if="authStore.isAdmin" to="/admin" class="navbar-item">Admin</router-link>
          <div class="navbar-user">
            <span class="username">{{ authStore.username }}</span>
            <span class="badge" :class="authStore.isAdmin ? 'badge-danger' : 'badge-success'">
              {{ authStore.isAdmin ? 'Admin' : 'User' }}
            </span>
            <button @click="handleLogout" class="btn btn-outline btn-sm">Logout</button>
          </div>
        </div>
      </div>
    </nav>
    <main class="main-content">
      <router-view />
    </main>
    <AgentCopilot v-if="authStore.isAuthenticated" />
  </div>
</template>

<script setup>
import { useAuthStore } from '@/stores/auth'
import { useRouter } from 'vue-router'
import AgentCopilot from '@/components/AgentCopilot.vue'

const authStore = useAuthStore()
const router = useRouter()

function handleLogout() {
  authStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.navbar {
  background-color: var(--card-bg);
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
  padding: 1rem 0;
}

.navbar-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.navbar-brand {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--primary-color);
  text-decoration: none;
}

.navbar-menu {
  display: flex;
  align-items: center;
  gap: 1.5rem;
}

.navbar-item {
  color: var(--text-secondary);
  text-decoration: none;
  font-weight: 500;
  transition: color 0.2s;
}

.navbar-item:hover,
.navbar-item.router-link-active {
  color: var(--primary-color);
}

.navbar-user {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.username {
  font-weight: 500;
}

.btn-sm {
  padding: 0.25rem 0.75rem;
  font-size: 0.75rem;
}

.main-content {
  padding: 2rem 0;
}

@media (max-width: 768px) {
  .navbar-menu {
    flex-wrap: wrap;
    gap: 1rem;
  }
}
</style>
