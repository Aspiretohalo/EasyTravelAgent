<template>
  <div class="home" :class="{ 'home--planning': isPlanning }">
    <!-- Nav -->
    <GlassNav>
      <router-link to="/history">
        <GlassButton variant="ghost">
          <Clock :size="18" />
          历史规划
        </GlassButton>
      </router-link>
    </GlassNav>

    <!-- Hero / Input Section -->
    <section class="hero" :class="{ 'hero--compact': isPlanning }">
      <Transition name="fade">
        <div v-if="!isPlanning" class="hero__brand">
          <h1 class="hero__title">
            <span class="hero__title-gradient">AI 智能规划</span>
            您的专属旅行
          </h1>
          <p class="hero__subtitle">告诉我你想去哪，剩下的交给我</p>
        </div>
      </Transition>

      <!-- Main Input Bar -->
      <div class="hero__input-bar glass-panel-heavy">
        <div class="hero__input-row">
          <MapPin :size="20" class="hero__input-icon" />
          <input
            ref="inputRef"
            v-model="inputText"
            class="hero__input"
            :placeholder="currentPlaceholder"
            @keydown.enter="handleStart"
            :disabled="planStore.isStreaming"
          />
          <div class="hero__input-actions">
            <button class="hero__icon-btn" title="语音输入" @click="handleVoice">
              <Mic :size="18" />
            </button>
            <button class="hero__icon-btn" title="上传文件" @click="handleUpload">
              <Paperclip :size="18" />
            </button>
            <GlassButton
              variant="primary"
              :disabled="!inputText.trim() || planStore.isStreaming"
              :loading="planStore.isStreaming"
              @click="handleStart"
            >
              <Sparkles :size="16" />
              <span class="hero__submit-text">开始规划</span>
            </GlassButton>
          </div>
        </div>

        <!-- Slot-filling chips -->
        <Transition name="fade">
          <div v-if="!isPlanning" class="hero__slots">
            <span class="hero__slots-label">试试说：</span>
            <button
              v-for="slot in slotPrompts"
              :key="slot.label"
              class="hero__slot-chip"
              @click="fillSlot(slot)"
            >
              {{ slot.label }}
            </button>
          </div>
        </Transition>
      </div>
    </section>

    <!-- Feature Cards (idle only) -->
    <Transition name="fade">
      <section v-if="!isPlanning && !hasResults" class="features">
        <GlassCard v-for="f in features" :key="f.title" :variant="f.color as any">
          <div class="feature-card">
            <component :is="f.icon" :size="32" :class="'feature-card__icon feature-card__icon--' + f.color" />
            <h3>{{ f.title }}</h3>
            <p>{{ f.description }}</p>
          </div>
        </GlassCard>
      </section>
    </Transition>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { MapPin, Sparkles, Mic, Paperclip, Clock, Route, ShieldCheck } from 'lucide-vue-next'
import GlassNav from '@/components/common/GlassNav.vue'
import GlassButton from '@/components/common/GlassButton.vue'
import GlassCard from '@/components/common/GlassCard.vue'
import { usePlanStore } from '@/stores/usePlanStore'

const planStore = usePlanStore()
const router = useRouter()

const inputRef = ref<HTMLInputElement>()
const inputText = ref('')

const isPlanning = computed(() => planStore.isStreaming)
const hasResults = computed(() => planStore.agentEvents.length > 0)

// --- Rotating placeholders ---
const placeholders = [
  '想去杭州看西湖，3天，不要太累...',
  '带父母去三亚晒太阳，不吃辣...',
  '成都4天美食之旅，顺便看熊猫...',
  '想去大理发呆，喜欢人少的地方...',
  '西安3天历史文化游，不想爬山...',
]
const currentPlaceholder = ref(placeholders[0])
let timer: ReturnType<typeof setInterval>
onMounted(() => {
  let i = 0
  timer = setInterval(() => {
    i = (i + 1) % placeholders.length
    currentPlaceholder.value = placeholders[i]
  }, 3500)
})
onUnmounted(() => clearInterval(timer))

// --- Slot-filling prompts ---
const slotPrompts = [
  { label: '杭州 3天', text: '杭州 3天游' },
  { label: '三亚 海边', text: '三亚海边度假，放松休闲' },
  { label: '成都 美食', text: '成都美食之旅，火锅串串' },
  { label: '带父母', text: '适合父母的轻松行程，不要太累' },
  { label: '亲子游', text: '亲子游，孩子友好，有趣好玩' },
  { label: '自然风光', text: '喜欢自然风光，山川湖泊' },
]

function fillSlot(slot: { label: string; text: string }) {
  inputText.value = inputText.value ? `${inputText.value}，${slot.text}` : slot.text
  nextTick(() => inputRef.value?.focus())
}

// --- Voice / File upload (visual only for now) ---
function handleVoice() {
  // TODO: integrate Web Speech API
  console.log('[Home] 语音输入暂未实现')
}
function handleUpload() {
  // TODO: integrate file upload (images, docs for context)
  console.log('[Home] 文件上传暂未实现')
}

// --- Parse user input into API params ---
function parseInput(text: string): { destination: string; days: number; tags: string[]; avoid: string[]; travelMonth?: number; budget?: string; companions?: string } {
  // Try to extract destination and days
  let destination = ''
  let days = 3

  // Pattern: "XX N天" or "XX游"
  const daysMatch = text.match(/(\d+)\s*天/)
  if (daysMatch) {
    days = Math.min(Math.max(parseInt(daysMatch[1]), 1), 14)
  }

  // Use the first 2-8 Chinese chars as destination
  const destMatch = text.match(/[\u4e00-\u9fa5]{2,8}/)
  if (destMatch) {
    destination = destMatch[0]
    // Filter out non-destination words
    const nonDest = ['想去', '打算', '计划', '旅游', '旅行', '逛逛', '玩玩', '度假', '避暑', '过年', '寒假', '暑假', '三天', '两天', '四天', '五天', '六天', '七天', '海边', '美食', '自然', '历史', '文化', '亲子', '轻松', '休闲', '不想', '不要', '不喜欢', '喜欢', '希望']
    for (const word of nonDest) {
      destination = destination.replace(word, '')
    }
  }

  // Extract preferences as tags
  const allTags = ['自然风光', '美食探店', '历史文化', '亲子游乐', '休闲度假', '户外运动', '浪漫约会', '网红打卡', '小众秘境']
  const tags: string[] = []
  for (const tag of allTags) {
    if (text.includes(tag)) tags.push(tag)
  }

  // Extract avoid patterns
  const avoid: string[] = []
  const avoidPatterns: [RegExp, string][] = [
    [/不[想吃要]*辣/, '辣食'],
    [/不[想爬要]*山/, '爬山'],
    [/不[想太要]*累/, '紧凑行程'],
    [/不[想逛要]*博物馆/, '博物馆'],
    [/不[想喜要]*拥挤/, '拥挤景区'],
    [/不[想喜要]*人多/, '拥挤景区'],
  ]
  for (const [pattern, label] of avoidPatterns) {
    if (pattern.test(text) && !avoid.includes(label)) avoid.push(label)
  }

  // Extract travel month from text
  let travelMonth: number | undefined
  const monthMatch = text.match(/(\d{1,2})\s*月/)
  if (monthMatch) {
    const m = parseInt(monthMatch[1])
    if (m >= 1 && m <= 12) travelMonth = m
  }
  // Seasonal keywords
  const seasonalMap: Record<string, number> = {
    '春节': 1, '过年': 1, '寒假': 1, '元旦': 1,
    '春天': 3, '春季': 3,
    '清明': 4, '五一': 5, '劳动节': 5,
    '夏天': 7, '暑假': 7, '夏季': 7,
    '国庆': 10, '十一': 10, '中秋': 9,
    '秋天': 10, '秋季': 10,
    '冬天': 12, '冬季': 12,
  }
  if (!travelMonth) {
    for (const [kw, m] of Object.entries(seasonalMap)) {
      if (text.includes(kw)) { travelMonth = m; break }
    }
  }

  // Extract budget level from text
  let budget: string | undefined
  if (/经济|省钱|穷游|预算有限|便宜/.test(text)) budget = 'budget'
  else if (/高端|奢华|五星|豪华|享受/.test(text)) budget = 'luxury'
  else if (/适中|中等|性价比/.test(text)) budget = 'moderate'

  // Extract companions from text
  let companions: string | undefined
  if (/带父母|父母|爸妈|老人/.test(text)) companions = 'family_elders'
  else if (/亲子|带娃|孩子|小朋友/.test(text)) companions = 'family_kids'
  else if (/情侣|蜜月|二人世界|约会/.test(text)) companions = 'couple'
  else if (/朋友|闺蜜|兄弟|结伴/.test(text)) companions = 'friends'
  else if (/一个人|独自|一人|solo/i.test(text)) companions = 'solo'

  return { destination: destination || '热门目的地', days, tags, avoid, travelMonth, budget, companions }
}

// --- Planning flow ---
function handleStart() {
  const text = inputText.value.trim()
  if (!text || planStore.isStreaming) return

  const parsed = parseInput(text)
  const params = new URLSearchParams()
  params.set('destination', parsed.destination)
  params.set('days', String(parsed.days))
  if (parsed.tags.length > 0) params.set('tags', parsed.tags.join(','))
  if (parsed.avoid.length > 0) params.set('avoid', parsed.avoid.join(','))
  if (parsed.travelMonth) params.set('travel_month', String(parsed.travelMonth))
  if (parsed.budget) params.set('budget', parsed.budget)
  if (parsed.companions) params.set('companions', parsed.companions)
  if (text) params.set('free_text', text)

  router.push(`/create?${params.toString()}`)
}

// --- Feature cards ---
const features = [
  { icon: Sparkles, title: 'AI 智能规划', description: '基于多节点AI协作，深度分析偏好，生成个性化行程', color: 'purple' },
  { icon: Route, title: '实时路径优化', description: '结合高德地图API，智能计算最优路线', color: 'blue' },
  { icon: ShieldCheck, title: '质量保障', description: '双检测机制审计行程，确保时间合理、景点质量达标', color: 'pink' },
]
</script>

<style scoped>
.home {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 72px;
  transition: padding-top 0.4s ease;
}

.home--planning {
  padding-top: 80px;
}

/* --- Hero --- */
.hero {
  width: 100%;
  max-width: 800px;
  padding: 80px 24px 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  transition: all 0.5s ease;
}

.hero--compact {
  padding-top: 16px;
  padding-bottom: 24px;
}

.hero__brand {
  text-align: center;
  margin-bottom: 48px;
}

.hero__title {
  font-size: 48px;
  font-weight: 800;
  color: #3d3560;
  line-height: 1.2;
  margin-bottom: 12px;
}

.hero__title-gradient {
  background: linear-gradient(135deg, var(--color-sakura-pink), var(--color-mist-blue), var(--color-lavender-purple));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-right: 12px;
}

.hero__subtitle {
  font-size: 17px;
  color: #7a6f9c;
}

/* --- Input Bar --- */
.hero__input-bar {
  width: 100%;
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  transition: all 0.4s ease;
}

.hero__input-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.hero__input-icon {
  color: rgba(0, 0, 0, 0.25);
  flex-shrink: 0;
}

.hero__input {
  flex: 1;
  border: none;
  background: transparent;
  font-size: 17px;
  color: #3d3560;
  outline: none;
  line-height: 1.6;
}

.hero__input::placeholder {
  color: rgba(0, 0, 0, 0.28);
  transition: opacity 0.5s ease;
}

.hero__input:disabled {
  opacity: 0.6;
}

.hero__input-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.hero__icon-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border: none;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.04);
  color: rgba(0, 0, 0, 0.35);
  cursor: pointer;
  transition: all 0.2s;
}

.hero__icon-btn:hover {
  background: rgba(168, 200, 232, 0.2);
  color: #3d5a80;
}

.hero__submit-text {
  display: inline;
}

@media (max-width: 600px) {
  .hero__submit-text {
    display: none;
  }
}

/* --- Slot-filling chips --- */
.hero__slots {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.hero__slots-label {
  font-size: 13px;
  color: rgba(0, 0, 0, 0.3);
  flex-shrink: 0;
}

.hero__slot-chip {
  padding: 5px 14px;
  border: 1px solid rgba(0, 0, 0, 0.08);
  border-radius: 20px;
  background: rgba(168, 200, 232, 0.12);
  cursor: pointer;
  font-size: 13px;
  color: #5a4f7c;
  transition: all 0.2s;
  white-space: nowrap;
}

.hero__slot-chip:hover {
  background: rgba(168, 200, 232, 0.3);
  border-color: var(--color-mist-blue);
}

/* --- Feature Cards --- */
.features {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
  max-width: 1200px;
  width: 100%;
  padding: 60px 24px 80px;
}

@media (max-width: 768px) {
  .features { grid-template-columns: 1fr; }
  .hero__title { font-size: 32px; }
}

.feature-card {
  text-align: center;
  padding: 16px 0;
}

.feature-card h3 {
  font-size: 18px;
  color: #4a3f6b;
  margin: 12px 0 8px;
}

.feature-card p {
  font-size: 14px;
  color: #7a6f9c;
  line-height: 1.6;
}

.feature-card__icon--purple { color: var(--color-lavender-purple); }
.feature-card__icon--blue { color: var(--color-mist-blue); }
.feature-card__icon--pink { color: var(--color-sakura-pink); }

/* --- Transitions --- */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.4s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
