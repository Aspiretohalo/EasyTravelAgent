<template>
  <nav class="glass-nav" :class="{ 'glass-nav--scrolled': scrolled }">
    <div class="glass-nav__inner">
      <router-link to="/" class="glass-nav__brand">
        <Compass :size="24" />
        <span>EasyTravel</span>
      </router-link>
      <div class="glass-nav__actions">
        <slot />
      </div>
    </div>
  </nav>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { Compass } from 'lucide-vue-next'

const scrolled = ref(false)

function handleScroll() {
  scrolled.value = window.scrollY > 20
}

onMounted(() => window.addEventListener('scroll', handleScroll))
onUnmounted(() => window.removeEventListener('scroll', handleScroll))
</script>

<style scoped>
.glass-nav {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 100;
  padding: 16px 24px;
  transition: all 0.3s ease;
}

.glass-nav--scrolled {
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  padding: 10px 24px;
}

.glass-nav__inner {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.glass-nav__brand {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 20px;
  font-weight: 700;
  color: #4a3f6b;
  text-decoration: none;
}

.glass-nav__actions {
  display: flex;
  align-items: center;
  gap: 12px;
}
</style>
