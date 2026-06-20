import { ref, onMounted, onUnmounted } from 'vue'

export type Breakpoint = 'xs' | 'sm' | 'md' | 'lg' | 'xl' | '2xl'

const breakpoints: Record<Breakpoint, number> = {
  'xs': 0,
  'sm': 640,
  'md': 768,
  'lg': 1024,
  'xl': 1280,
  '2xl': 1536,
}

export function useResponsive() {
  const current = ref<Breakpoint>('lg')

  function update() {
    const width = window.innerWidth
    if (width >= breakpoints['2xl']) current.value = '2xl'
    else if (width >= breakpoints['xl']) current.value = 'xl'
    else if (width >= breakpoints['lg']) current.value = 'lg'
    else if (width >= breakpoints['md']) current.value = 'md'
    else if (width >= breakpoints['sm']) current.value = 'sm'
    else current.value = 'xs'
  }

  onMounted(() => {
    update()
    window.addEventListener('resize', update)
  })

  onUnmounted(() => {
    window.removeEventListener('resize', update)
  })

  return { current, breakpoints }
}
