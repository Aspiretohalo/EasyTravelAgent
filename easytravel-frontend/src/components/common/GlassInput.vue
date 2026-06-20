<template>
  <div class="glass-input-wrapper">
    <component :is="icon" v-if="icon" class="glass-input__icon glass-input__icon--left" :size="18" />
    <input
      :type="type"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      class="glass-input"
      :class="{ 'glass-input--has-left-icon': icon, 'glass-input--has-right-icon': clearable && modelValue }"
      @input="$emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <button
      v-if="clearable && modelValue"
      class="glass-input__clear"
      @click="$emit('update:modelValue', '')"
      type="button"
    >
      <X :size="16" />
    </button>
  </div>
</template>

<script setup lang="ts">
import { X } from 'lucide-vue-next'
import type { Component } from 'vue'

defineProps<{
  modelValue: string
  placeholder?: string
  type?: string
  icon?: Component
  clearable?: boolean
  disabled?: boolean
}>()

defineEmits<{
  'update:modelValue': [value: string]
}>()
</script>

<style scoped>
.glass-input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.glass-input {
  width: 100%;
  padding: 12px 16px;
  background: #f8f9fb;
  border: 1px solid rgba(0, 0, 0, 0.1);
  border-radius: var(--radius-md);
  font-size: 16px;
  color: #3d3560;
  outline: none;
  transition: all 0.3s ease;
}

.glass-input::placeholder {
  color: rgba(0, 0, 0, 0.3);
}

.glass-input:focus {
  border-color: var(--color-mist-blue);
  box-shadow: 0 0 0 3px rgba(168, 200, 232, 0.2);
  background: #fff;
}

.glass-input--has-left-icon {
  padding-left: 44px;
}

.glass-input--has-right-icon {
  padding-right: 44px;
}

.glass-input__icon--left {
  position: absolute;
  left: 14px;
  color: rgba(0, 0, 0, 0.3);
  pointer-events: none;
}

.glass-input__clear {
  position: absolute;
  right: 12px;
  background: none;
  border: none;
  cursor: pointer;
  color: rgba(0, 0, 0, 0.3);
  padding: 4px;
}
</style>
