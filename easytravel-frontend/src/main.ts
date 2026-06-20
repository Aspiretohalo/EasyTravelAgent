import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './assets/styles/base.css'

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')

// Initialize auth state after mount so router is ready
import { useAuthStore } from './stores/useAuthStore'
const authStore = useAuthStore()
authStore.init()
