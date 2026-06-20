import { ref } from 'vue'

export function useDebounce<T>(fn: (value: T) => void, delay = 300) {
  const timer = ref<ReturnType<typeof setTimeout> | null>(null)

  function debounced(value: T) {
    if (timer.value) clearTimeout(timer.value)
    timer.value = setTimeout(() => fn(value), delay)
  }

  return { debounced }
}
