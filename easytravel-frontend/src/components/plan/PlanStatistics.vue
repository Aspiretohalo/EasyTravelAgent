<template>
  <div class="stats-panel glass-panel" v-if="hasData">
    <h3 class="stats-panel__title">行程统计</h3>

    <!-- Summary Cards -->
    <div class="stats-panel__summary">
      <div class="stats-card">
        <span class="stats-card__value">{{ totalSpots }}</span>
        <span class="stats-card__label">总景点数</span>
      </div>
      <div class="stats-card">
        <span class="stats-card__value">{{ totalDays }}</span>
        <span class="stats-card__label">行程天数</span>
      </div>
      <div class="stats-card">
        <span class="stats-card__value">{{ totalHours }}h</span>
        <span class="stats-card__label">预估活动时长</span>
      </div>
      <div class="stats-card">
        <span class="stats-card__value">{{ estimatedCost }}</span>
        <span class="stats-card__label">预估费用</span>
      </div>
    </div>

    <!-- Charts Row -->
    <div class="stats-panel__charts">
      <div ref="pieChartRef" class="stats-panel__chart"></div>
      <div ref="barChartRef" class="stats-panel__chart"></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import type { DayPlan } from '@/types/plan'

const props = defineProps<{ days: DayPlan[] }>()

const pieChartRef = ref<HTMLElement>()
const barChartRef = ref<HTMLElement>()
let pieChart: echarts.ECharts | null = null
let barChart: echarts.ECharts | null = null

const hasData = computed(() => props.days.length > 0)

const totalDays = computed(() => props.days.length)

const totalSpots = computed(() =>
  props.days.reduce((sum, d) => sum + (d.spots?.length || 0), 0)
)

const totalHours = computed(() => {
  const mins = props.days.reduce((sum, d) => sum + (d.totalDuration || 0), 0)
  return Math.round(mins / 60)
})

const estimatedCost = computed(() => {
  // Rough estimate: 200-800 per spot based on simple heuristics
  const count = totalSpots.value
  const mid = Math.round(count * 350)
  return `¥${Math.max(mid, 200)}-${Math.max(mid + 200, 400)}`
})

// Category detection from spot names (simple keyword matching)
function detectCategory(name: string): string {
  const cats: [string, RegExp][] = [
    ['自然风光', /山|湖|海|岛|瀑布|森林|公园|湿地|草原|峡谷|溶洞/],
    ['历史文化', /寺|庙|宫|殿|博物馆|故居|遗址|古城|塔|碑|陵/],
    ['美食购物', /街|夜市|广场|商场|市场|步行街/],
    ['休闲娱乐', /乐园|温泉|动物园|海洋馆|水族馆|剧院|演出/],
    ['网红打卡', /打卡|网红|拍照|观景台|栈道|索道/],
  ]
  for (const [cat, pattern] of cats) {
    if (pattern.test(name)) return cat
  }
  return '其他'
}

function renderCharts() {
  const allSpots = props.days.flatMap(d => d.spots || [])

  // Pie chart: category distribution
  if (pieChartRef.value) {
    if (!pieChart) pieChart = echarts.init(pieChartRef.value)
    const catMap = new Map<string, number>()
    allSpots.forEach(s => {
      const cat = detectCategory(s.spotName || '')
      catMap.set(cat, (catMap.get(cat) || 0) + 1)
    })
    pieChart.setOption({
      tooltip: { trigger: 'item' },
      legend: { bottom: 0, textStyle: { fontSize: 12, color: '#6a5f8c' } },
      series: [{
        type: 'pie',
        radius: ['40%', '70%'],
        center: ['50%', '45%'],
        itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 2 },
        label: { show: false },
        data: Array.from(catMap.entries()).map(([name, value]) => ({ name, value })),
        color: ['#f0c4d0', '#a8c8e8', '#c4b5e0', '#a8d8c8', '#f5d4a0', '#d4d4d4'],
      }],
    }, true)
  }

  // Bar chart: daily duration
  if (barChartRef.value) {
    if (!barChart) barChart = echarts.init(barChartRef.value)
    const labels = props.days.map(d => `Day ${d.dayIndex}`)
    const values = props.days.map(d => Math.round((d.totalDuration || 0) / 60))
    barChart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: {
        type: 'category',
        data: labels,
        axisLine: { lineStyle: { color: '#d4cce8' } },
        axisLabel: { color: '#6a5f8c', fontSize: 12 },
      },
      yAxis: {
        type: 'value',
        name: '小时',
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { lineStyle: { color: '#e8e4f2' } },
        axisLabel: { color: '#6a5f8c', fontSize: 12 },
      },
      series: [{
        type: 'bar',
        data: values,
        barWidth: '50%',
        itemStyle: {
          borderRadius: [6, 6, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#a8c8e8' },
            { offset: 1, color: '#f0c4d0' },
          ]),
        },
      }],
      grid: { top: 10, bottom: 10, left: 40, right: 10 },
    }, true)
  }
}

onMounted(() => {
  nextTick(renderCharts)
})

watch(() => props.days, () => {
  nextTick(renderCharts)
}, { deep: true })
</script>

<style scoped>
.stats-panel {
  padding: 24px;
  margin-top: 24px;
}

.stats-panel__title {
  font-size: 18px;
  font-weight: 700;
  color: #4a3f6b;
  margin-bottom: 20px;
}

.stats-panel__summary {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 24px;
}

@media (max-width: 600px) {
  .stats-panel__summary {
    grid-template-columns: repeat(2, 1fr);
  }
}

.stats-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16px 12px;
  background: #fafbfc;
  border-radius: var(--radius-md);
  border: 1px solid rgba(0,0,0,0.06);
}

.stats-card__value {
  font-size: 24px;
  font-weight: 700;
  color: #4a3f6b;
}

.stats-card__label {
  font-size: 12px;
  color: #7a6f9c;
  margin-top: 4px;
}

.stats-panel__charts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

@media (max-width: 768px) {
  .stats-panel__charts {
    grid-template-columns: 1fr;
  }
}

.stats-panel__chart {
  height: 280px;
}
</style>
