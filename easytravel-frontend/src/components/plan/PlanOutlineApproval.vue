<template>
  <Transition name="slide-up">
    <div v-if="visible" class="glass-panel outline-approval">
      <div class="outline-approval__header">
        <h3>行程大纲确认</h3>
        <button class="outline-approval__close" @click="$emit('dismiss')">
          <X :size="20" />
        </button>
      </div>

      <div class="outline-approval__summary">
        <div class="outline-approval__info">
          <MapPin :size="16" />
          <span>{{ destination }}</span>
          <span class="outline-approval__days">{{ days }}天</span>
        </div>
        <div v-if="highlights?.length" class="outline-approval__highlights">
          <Star v-for="(h, i) in highlights" :key="i" :size="14" />
          <span v-for="(h, i) in highlights" :key="'t'+i" class="outline-approval__highlight">{{ h }}</span>
        </div>
      </div>

      <div class="outline-approval__daily">
        <div v-for="outline in dailyOutlines" :key="outline.day_index" class="outline-approval__day">
          <span class="outline-approval__day-label">Day {{ outline.day_index }}</span>
          <span class="outline-approval__day-theme">{{ outline.theme }}</span>
          <span class="outline-approval__day-count">{{ outline.spot_count || outline.spots_preview?.length || 0 }}个景点</span>
          <button class="outline-approval__tweak" @click="startTweak(outline.day_index)">
            <Edit2 :size="14" />
            微调
          </button>
        </div>
      </div>

      <div class="outline-approval__actions">
        <GlassButton variant="secondary" @click="$emit('dismiss')">修改</GlassButton>
        <GlassButton variant="primary" @click="$emit('approve')">
          <CheckCircle2 :size="18" />
          确认行程
        </GlassButton>
      </div>

      <!-- Tweak feedback modal -->
      <Transition name="fade">
        <div v-if="tweakDay !== null" class="outline-approval__overlay" @click.self="tweakDay = null">
          <div class="outline-approval__tweak-modal glass-panel">
            <h4>微调 Day {{ tweakDay }}</h4>
            <textarea
              v-model="tweakFeedback"
              placeholder="描述你想要的调整，例如：不想去人太多的地方、希望多安排自然景点..."
              rows="3"
              class="outline-approval__tweak-input"
            ></textarea>
            <div class="outline-approval__tweak-actions">
              <GlassButton variant="ghost" @click="tweakDay = null">取消</GlassButton>
              <GlassButton variant="primary" @click="submitTweak">提交调整</GlassButton>
            </div>
          </div>
        </div>
      </Transition>
    </div>
  </Transition>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { X, MapPin, Star, Edit2, CheckCircle2 } from 'lucide-vue-next'
import GlassButton from '@/components/common/GlassButton.vue'

defineProps<{
  visible: boolean
  destination: string
  days: number
  highlights?: string[]
  dailyOutlines?: Array<{
    day_index: number
    theme: string
    spot_count?: number
    spots_preview?: string[]
  }>
}>()

const emit = defineEmits<{
  approve: []
  dismiss: []
  tweak: [dayIndex: number, feedback: string]
}>()

const tweakDay = ref<number | null>(null)
const tweakFeedback = ref('')

function startTweak(dayIndex: number) {
  tweakDay.value = dayIndex
  tweakFeedback.value = ''
}

function submitTweak() {
  if (tweakDay.value !== null) {
    emit('tweak', tweakDay.value, tweakFeedback.value || '请调整这一天')
    tweakDay.value = null
    tweakFeedback.value = ''
  }
}
</script>

<style scoped>
.outline-approval {
  position: fixed;
  bottom: 24px;
  left: 50%;
  transform: translateX(-50%);
  width: 90%;
  max-width: 640px;
  padding: 24px;
  z-index: 50;
}

.outline-approval__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.outline-approval__header h3 {
  font-size: 18px;
  font-weight: 700;
  color: #4a3f6b;
}

.outline-approval__close {
  background: none;
  border: none;
  cursor: pointer;
  color: #6a5f8c;
  padding: 4px;
}

.outline-approval__info {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
  font-size: 15px;
  color: #4a3f6b;
}

.outline-approval__days {
  padding: 2px 10px;
  background: rgba(168,200,232,0.2);
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
}

.outline-approval__highlights {
  display: flex;
  align-items: center;
  gap: 4px 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;
  color: var(--color-peach-orange);
}

.outline-approval__highlight {
  font-size: 13px;
  color: #7a6f9c;
}

.outline-approval__daily {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 20px;
}

.outline-approval__day {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  background: #f8f9fb;
  border-radius: var(--radius-sm);
}

.outline-approval__day-label {
  font-weight: 600;
  font-size: 14px;
  color: #4a3f6b;
}

.outline-approval__day-theme {
  flex: 1;
  font-size: 13px;
  color: #6a5f8c;
}

.outline-approval__day-count {
  font-size: 12px;
  color: rgba(0,0,0,0.35);
}

.outline-approval__tweak {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  background: #f0f1f4;
  border: 1px solid rgba(0,0,0,0.08);
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
  color: #6a5f8c;
}

.outline-approval__actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

.slide-up-enter-active { animation: slideUp 0.35s ease; }
.slide-up-leave-active { animation: slideDown 0.25s ease; }

@keyframes slideUp {
  from { transform: translateX(-50%) translateY(100%); opacity: 0; }
  to { transform: translateX(-50%) translateY(0); opacity: 1; }
}

@keyframes slideDown {
  from { transform: translateX(-50%) translateY(0); opacity: 1; }
  to { transform: translateX(-50%) translateY(100%); opacity: 0; }
}

/* Tweak modal */
.outline-approval__overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.35);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 60;
}

.outline-approval__tweak-modal {
  width: 90%;
  max-width: 420px;
  padding: 24px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.outline-approval__tweak-modal h4 {
  font-size: 16px;
  font-weight: 700;
  color: #4a3f6b;
  margin: 0;
}

.outline-approval__tweak-input {
  width: 100%;
  padding: 12px;
  border: 1px solid rgba(184,169,201,0.3);
  border-radius: 8px;
  font-size: 14px;
  color: #4a3f6b;
  background: #f8f9fb;
  resize: vertical;
  font-family: inherit;
}

.outline-approval__tweak-input::placeholder {
  color: rgba(0,0,0,0.3);
}

.outline-approval__tweak-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

.fade-enter-active { animation: fadeIn 0.2s ease; }
.fade-leave-active { animation: fadeIn 0.15s ease reverse; }

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
</style>
