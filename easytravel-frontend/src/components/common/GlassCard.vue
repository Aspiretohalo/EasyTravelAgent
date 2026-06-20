<template>
  <div class="glass-card" :class="variantClass">
    <slot />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  variant?: 'default' | 'pink' | 'blue' | 'purple' | 'peach'
}>()

const variantClass = computed(() => {
  return props.variant && props.variant !== 'default' ? `glass-card--${props.variant}` : ''
})
</script>

<style scoped>
.glass-card {
  background: #ffffff;
  border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: var(--radius-lg);
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.05);
  padding: 24px;
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}

.glass-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
}

.glass-card--pink {
  background: linear-gradient(135deg, #fff, rgba(240, 196, 208, 0.12));
}

.glass-card--blue {
  background: linear-gradient(135deg, #fff, rgba(168, 200, 232, 0.12));
}

.glass-card--purple {
  background: linear-gradient(135deg, #fff, rgba(184, 169, 201, 0.12));
}

.glass-card--peach {
  background: linear-gradient(135deg, #fff, rgba(245, 196, 161, 0.12));
}
</style>
