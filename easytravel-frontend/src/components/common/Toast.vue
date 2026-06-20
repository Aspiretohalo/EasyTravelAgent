<template>
  <Teleport to="body">
    <Transition name="toast">
      <div v-if="visible" class="toast" :class="`toast--${type}`">
        <component :is="iconComponent" :size="18" />
        <span>{{ message }}</span>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { ref, computed, watchEffect } from 'vue'
import { CheckCircle2, XCircle, AlertTriangle, Info } from 'lucide-vue-next'

const props = defineProps<{
  message: string
  type?: 'success' | 'error' | 'warning' | 'info'
  duration?: number
}>()

const visible = ref(false)

const iconComponent = computed(() => {
  switch (props.type) {
    case 'success': return CheckCircle2
    case 'error': return XCircle
    case 'warning': return AlertTriangle
    default: return Info
  }
})

watchEffect(() => {
  if (props.message) {
    visible.value = true
    setTimeout(() => {
      visible.value = false
    }, props.duration || 3000)
  }
})
</script>

<style scoped>
.toast {
  position: fixed;
  top: 24px;
  right: 24px;
  z-index: 1000;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 20px;
  border-radius: var(--radius-md);
  backdrop-filter: blur(20px);
  font-size: 14px;
  font-weight: 500;
}

.toast--success { background: rgba(72, 199, 142, 0.2); border: 1px solid rgba(72, 199, 142, 0.3); color: #257953; }
.toast--error { background: rgba(241, 70, 104, 0.2); border: 1px solid rgba(241, 70, 104, 0.3); color: #c0392b; }
.toast--warning { background: rgba(255, 184, 77, 0.2); border: 1px solid rgba(255, 184, 77, 0.3); color: #946c34; }
.toast--info { background: rgba(72, 149, 239, 0.2); border: 1px solid rgba(72, 149, 239, 0.3); color: #2c5282; }

.toast-enter-active { animation: slideIn 0.3s ease; }
.toast-leave-active { animation: slideOut 0.3s ease; }

@keyframes slideIn {
  from { transform: translateX(100%); opacity: 0; }
  to { transform: translateX(0); opacity: 1; }
}

@keyframes slideOut {
  from { transform: translateX(0); opacity: 1; }
  to { transform: translateX(100%); opacity: 0; }
}
</style>
