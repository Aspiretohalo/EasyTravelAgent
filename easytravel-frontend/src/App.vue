<template>
  <router-view v-slot="{ Component }">
    <Transition name="page" mode="out-in">
      <component :is="Component" />
    </Transition>
  </router-view>
  <Toast
    :message="toastMessage"
    :type="toastType"
    :duration="4000"
    :key="toastCounter"
  />
</template>

<script setup lang="ts">
import Toast from '@/components/common/Toast.vue'
import { useToast } from '@/composables/useToast'

const { message: toastMessage, type: toastType, counter: toastCounter } = useToast()
</script>

<style>
.page-enter-active,
.page-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}

.page-enter-from {
  opacity: 0;
  transform: translateY(10px);
}

.page-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}
</style>
