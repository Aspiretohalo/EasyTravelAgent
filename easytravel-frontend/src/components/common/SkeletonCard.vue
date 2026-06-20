<template>
  <div class="skeleton-card">
    <div class="skeleton-card__header"></div>
    <div class="skeleton-card__body">
      <div class="skeleton-card__line skeleton-card__line--long"></div>
      <div class="skeleton-card__line skeleton-card__line--medium"></div>
      <div class="skeleton-card__line skeleton-card__line--short"></div>
    </div>
  </div>
</template>

<style scoped>
.skeleton-card {
  background: #f8f9fb;
  border-radius: var(--radius-lg);
  padding: 24px;
  border: 1px solid rgba(0, 0, 0, 0.06);
}

.skeleton-card__header {
  height: 32px;
  background: linear-gradient(90deg, #e8eaef 25%, #f0f1f4 50%, #e8eaef 75%);
  background-size: 200% 100%;
  animation: pulse 1.5s ease-in-out infinite;
  border-radius: 6px;
  margin-bottom: 20px;
}

.skeleton-card__line {
  height: 14px;
  background: linear-gradient(90deg, #eef0f3 25%, #f5f5f8 50%, #eef0f3 75%);
  background-size: 200% 100%;
  animation: pulse 1.5s ease-in-out infinite;
  border-radius: 6px;
  margin-bottom: 12px;
}

.skeleton-card__line--long { width: 90%; }
.skeleton-card__line--medium { width: 70%; }
.skeleton-card__line--short { width: 50%; }

@keyframes pulse {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
</style>
