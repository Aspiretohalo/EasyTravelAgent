<template>
  <div class="spinner" :class="`spinner--${size}`">
    <div class="spinner__ring"></div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  size?: 'sm' | 'md' | 'lg'
}>()
</script>

<style scoped>
.spinner { display: flex; justify-content: center; align-items: center; }
.spinner--sm .spinner__ring { width: 20px; height: 20px; border-width: 2px; }
.spinner--md .spinner__ring { width: 36px; height: 36px; border-width: 3px; }
.spinner--lg .spinner__ring { width: 56px; height: 56px; border-width: 4px; }

.spinner__ring {
  border-style: solid;
  border-color: rgba(168, 200, 232, 0.2);
  border-top-color: var(--color-mist-blue);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin { to { transform: rotate(360deg); } }
</style>
