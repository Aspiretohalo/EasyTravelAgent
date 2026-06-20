<template>
  <div class="glass-panel plan-input-panel">
    <h2 class="plan-input-panel__title">规划您的旅程</h2>

    <div class="plan-input-panel__field">
      <label>目的地</label>
      <GlassInput
        v-model="form.destination"
        placeholder="输入目的地，如：杭州、三亚..."
      />
    </div>

    <div class="plan-input-panel__field">
      <label>行程天数</label>
      <div class="plan-input-panel__days">
        <button
          v-for="d in [1,2,3,4,5,6,7]"
          :key="d"
          :class="['day-btn', { 'day-btn--active': form.days === d }]"
          @click="form.days = d"
        >
          {{ d }}天
        </button>
      </div>
    </div>

    <div class="plan-input-panel__field">
      <label>出行月份</label>
      <select v-model.number="form.travelMonth" class="plan-input-panel__month-select">
        <option v-for="m in monthOptions" :key="m.label" :value="m.value">{{ m.label }}</option>
      </select>
    </div>

    <div class="plan-input-panel__field">
      <label>预算水平</label>
      <select v-model="form.budget" class="plan-input-panel__month-select">
        <option v-for="b in budgetOptions" :key="b.label" :value="b.value">{{ b.label }}</option>
      </select>
    </div>

    <div class="plan-input-panel__field">
      <label>同行人员</label>
      <select v-model="form.companions" class="plan-input-panel__month-select">
        <option v-for="c in companionOptions" :key="c.label" :value="c.value">{{ c.label }}</option>
      </select>
    </div>

    <div class="plan-input-panel__field">
      <label>旅行偏好</label>
      <div class="plan-input-panel__tags">
        <button
          v-for="tag in availableTags"
          :key="tag"
          :class="['tag-btn', { 'tag-btn--active': form.tags.includes(tag) }]"
          @click="toggleTag(tag)"
        >
          {{ tag }}
        </button>
      </div>
    </div>

    <div class="plan-input-panel__field">
      <label>避讳类型</label>
      <div class="plan-input-panel__tags">
        <button
          v-for="tag in avoidTags"
          :key="tag"
          :class="['tag-btn', 'tag-btn--avoid', { 'tag-btn--active': form.avoid.includes(tag) }]"
          @click="toggleAvoid(tag)"
        >
          {{ tag }}
        </button>
      </div>
    </div>

    <GlassButton
      variant="primary"
      :disabled="!form.destination || form.days < 1"
      :loading="loading"
      @click="$emit('submit', { ...form })"
    >
      <Sparkles :size="18" />
      开始规划
    </GlassButton>
  </div>
</template>

<script setup lang="ts">
import { reactive } from 'vue'
import { Sparkles } from 'lucide-vue-next'
import GlassInput from '@/components/common/GlassInput.vue'
import GlassButton from '@/components/common/GlassButton.vue'

defineProps<{ loading?: boolean }>()
defineEmits<{ submit: [data: { destination: string; days: number; tags: string[]; avoid: string[]; travelMonth?: number; budget?: string; companions?: string }] }>()

const form = reactive({
  destination: '',
  days: 3,
  tags: [] as string[],
  avoid: [] as string[],
  travelMonth: undefined as number | undefined,
  budget: undefined as string | undefined,
  companions: undefined as string | undefined,
})

const availableTags = ['自然风光', '历史文化', '美食探店', '购物天堂', '亲子游乐', '浪漫约会', '户外运动', '休闲度假', '网红打卡', '小众秘境']
const avoidTags = ['购物', '爬山', '博物馆', '宗教场所', '拥挤景区']
const monthOptions = [
  { value: undefined, label: '不限月份' },
  { value: 1, label: '1月' }, { value: 2, label: '2月' }, { value: 3, label: '3月' },
  { value: 4, label: '4月' }, { value: 5, label: '5月' }, { value: 6, label: '6月' },
  { value: 7, label: '7月' }, { value: 8, label: '8月' }, { value: 9, label: '9月' },
  { value: 10, label: '10月' }, { value: 11, label: '11月' }, { value: 12, label: '12月' },
]
const budgetOptions = [
  { value: undefined, label: '不限预算' },
  { value: 'budget', label: '经济实惠' },
  { value: 'moderate', label: '适中预算' },
  { value: 'luxury', label: '高端享受' },
]
const companionOptions = [
  { value: undefined, label: '不限' },
  { value: 'solo', label: '独自出行' },
  { value: 'couple', label: '情侣' },
  { value: 'family_elders', label: '带父母' },
  { value: 'family_kids', label: '亲子' },
  { value: 'friends', label: '朋友结伴' },
]

function toggleTag(tag: string) {
  const idx = form.tags.indexOf(tag)
  if (idx >= 0) form.tags.splice(idx, 1)
  else form.tags.push(tag)
}

function toggleAvoid(tag: string) {
  const idx = form.avoid.indexOf(tag)
  if (idx >= 0) form.avoid.splice(idx, 1)
  else form.avoid.push(tag)
}
</script>

<style scoped>
.plan-input-panel {
  padding: 32px;
}

.plan-input-panel__title {
  font-size: 24px;
  font-weight: 700;
  color: #4a3f6b;
  margin-bottom: 28px;
}

.plan-input-panel__field {
  margin-bottom: 24px;
}

.plan-input-panel__field label {
  display: block;
  font-size: 14px;
  font-weight: 600;
  color: #6a5f8c;
  margin-bottom: 10px;
}

.plan-input-panel__days {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.day-btn {
  padding: 8px 16px;
  border: 1px solid rgba(0,0,0,0.08);
  border-radius: var(--radius-sm);
  background: #f5f6f9;
  cursor: pointer;
  font-size: 14px;
  color: #5a4f7c;
  transition: all 0.2s;
}

.day-btn--active {
  background: linear-gradient(135deg, rgba(240,196,208,0.4), rgba(168,200,232,0.4));
  border-color: var(--color-mist-blue);
  font-weight: 600;
}

.plan-input-panel__month-select {
  width: 100%;
  padding: 10px 14px;
  border: 1px solid rgba(0,0,0,0.08);
  border-radius: var(--radius-sm);
  background: #f5f6f9;
  font-size: 14px;
  color: #5a4f7c;
  cursor: pointer;
  outline: none;
  transition: border-color 0.2s;
}

.plan-input-panel__month-select:focus {
  border-color: var(--color-mist-blue);
}

.plan-input-panel__tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.tag-btn {
  padding: 6px 14px;
  border: 1px solid rgba(0,0,0,0.08);
  border-radius: 20px;
  background: #f5f6f9;
  cursor: pointer;
  font-size: 13px;
  color: #5a4f7c;
  transition: all 0.2s;
}

.tag-btn--active {
  background: rgba(168,200,232,0.25);
  border-color: var(--color-mist-blue);
  font-weight: 500;
}

.tag-btn--avoid.tag-btn--active {
  background: rgba(241,70,104,0.15);
  border-color: rgba(241,70,104,0.4);
}
</style>
