<template>
  <button
    :class="[
      'glass-btn',
      `glass-btn--${variant}`,
      { 'glass-btn--loading': loading, 'glass-btn--disabled': disabled }
    ]"
    :disabled="disabled || loading"
    @click="$emit('click')"
  >
    <span v-if="loading" class="glass-btn__spinner"></span>
    <slot />
  </button>
</template>

<script setup lang="ts">
defineProps<{
  variant?: 'primary' | 'secondary' | 'ghost'
  loading?: boolean
  disabled?: boolean
}>()

defineEmits<{
  click: []
}>()
</script>

<style scoped>
.glass-btn {
  padding: 12px 28px;
  border: 1px solid rgba(0, 0, 0, 0.08);
  border-radius: var(--radius-md);
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.glass-btn--primary {
  background: linear-gradient(135deg, rgba(240, 196, 208, 0.7), rgba(168, 200, 232, 0.7));
  color: #4a3f6b;
}

.glass-btn--secondary {
  background: #f0f1f4;
  color: #5a4f7c;
}

.glass-btn--ghost {
  background: transparent;
  border-color: transparent;
  color: #6a5f8c;
}

.glass-btn:hover:not(:disabled) {
  transform: scale(1.03);
  box-shadow: 0 8px 25px rgba(168, 200, 232, 0.35);
}

.glass-btn--disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.glass-btn__spinner {
  width: 16px;
  height: 16px;
  border: 2px solid transparent;
  border-top-color: currentColor;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
