import { ref } from 'vue'

const message = ref('')
const type = ref<'success' | 'error' | 'warning' | 'info'>('info')
const counter = ref(0)

export function showToast(msg: string, toastType: 'success' | 'error' | 'warning' | 'info' = 'info') {
  message.value = msg
  type.value = toastType
  counter.value++
}

export function useToast() {
  return { message, type, counter, showToast }
}
