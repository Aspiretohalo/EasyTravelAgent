<template>
  <div class="login">
    <div class="glass-panel-heavy login__card">
      <div class="login__header">
        <Compass :size="32" />
        <h1>EasyTravel</h1>
        <p>登录后开始智能旅行规划</p>
      </div>

      <div class="login__tabs">
        <button
          :class="['login__tab', { 'login__tab--active': activeTab === 'sms' }]"
          @click="activeTab = 'sms'"
        >
          验证码登录
        </button>
        <button
          :class="['login__tab', { 'login__tab--active': activeTab === 'password' }]"
          @click="activeTab = 'password'"
        >
          密码登录
        </button>
      </div>

      <!-- SMS Login -->
      <form v-if="activeTab === 'sms'" @submit.prevent="handleSmsLogin" class="login__form">
        <GlassInput v-model="phone" placeholder="请输入手机号" type="tel" />
        <div class="login__sms-row">
          <GlassInput v-model="code" placeholder="验证码" />
          <GlassButton
            variant="secondary"
            :disabled="countdown > 0"
            @click="sendCode"
            type="button"
          >
            {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
          </GlassButton>
        </div>
        <GlassButton variant="primary" :loading="loading" type="submit" style="width: 100%">
          登录
        </GlassButton>
      </form>

      <!-- Password Login -->
      <form v-else @submit.prevent="handlePasswordLogin" class="login__form">
        <GlassInput v-model="phone" placeholder="请输入手机号" type="tel" />
        <GlassInput v-model="password" placeholder="请输入密码" type="password" />
        <GlassButton variant="primary" :loading="loading" type="submit" style="width: 100%">
          登录
        </GlassButton>
      </form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Compass } from 'lucide-vue-next'
import GlassInput from '@/components/common/GlassInput.vue'
import GlassButton from '@/components/common/GlassButton.vue'
import { sendSmsCode, login } from '@/api/auth'
import { useAuthStore } from '@/stores/useAuthStore'

const router = useRouter()
const authStore = useAuthStore()

const activeTab = ref<'sms' | 'password'>('sms')
const phone = ref('')
const code = ref('')
const password = ref('')
const countdown = ref(0)
const loading = ref(false)

async function sendCode() {
  if (!phone.value) return
  try {
    await sendSmsCode(phone.value, 'login')
    countdown.value = 60
    const timer = setInterval(() => {
      countdown.value--
      if (countdown.value <= 0) clearInterval(timer)
    }, 1000)
  } catch {}
}

async function handleSmsLogin() {
  loading.value = true
  try {
    await authStore.login({ phone: phone.value, code: code.value, channel: 'PHONE_CODE' })
    router.push('/')
  } finally {
    loading.value = false
  }
}

async function handlePasswordLogin() {
  loading.value = true
  try {
    await authStore.login({ phone: phone.value, password: password.value, channel: 'PASSWORD' })
    router.push('/')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.login__card {
  width: 100%;
  max-width: 420px;
  padding: 40px 32px;
}

.login__header {
  text-align: center;
  margin-bottom: 32px;
  color: #4a3f6b;
}

.login__header h1 {
  font-size: 28px;
  font-weight: 700;
  margin: 12px 0 8px;
}

.login__header p {
  font-size: 14px;
  color: #7a6f9c;
}

.login__tabs {
  display: flex;
  gap: 0;
  margin-bottom: 24px;
  border-radius: var(--radius-md);
  background: #f0f1f4;
  padding: 4px;
}

.login__tab {
  flex: 1;
  padding: 10px;
  border: none;
  background: transparent;
  cursor: pointer;
  font-size: 14px;
  color: #6a5f8c;
  border-radius: var(--radius-sm);
  transition: all 0.2s;
}

.login__tab--active {
  background: #fff;
  color: #4a3f6b;
  font-weight: 600;
  box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}

.login__form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.login__sms-row {
  display: flex;
  gap: 12px;
}

.login__sms-row > :first-child {
  flex: 1;
}
</style>
