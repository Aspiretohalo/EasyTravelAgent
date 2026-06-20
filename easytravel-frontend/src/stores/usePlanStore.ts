import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { PlanTask, DayPlan, RouteAlternative } from '@/types/plan'
import type { ParsedSSEEvent, PlanOutlineEvent, PlanPitfallsEvent, PlanSourcesEvent } from '@/types/sse'

export const usePlanStore = defineStore('plan', () => {
  const currentPlan = ref<PlanTask | null>(null)
  const agentEvents = ref<ParsedSSEEvent[]>([])
  const isStreaming = ref(false)
  const timeline = ref<DayPlan[]>([])
  const outline = ref<PlanOutlineEvent | null>(null)
  const routes = ref<RouteAlternative[]>([])
  const activeRouteIndex = ref(0)
  const pitfalls = ref<PlanPitfallsEvent['pitfalls']>([])
  const sources = ref<PlanSourcesEvent['sources']>([])

  const thoughtNodes = computed(() =>
    agentEvents.value.filter(e => e.type === 'agent:thought')
  )

  const errors = computed(() =>
    agentEvents.value.filter(e => e.type === 'agent:error')
  )

  function startStream() {
    isStreaming.value = true
    agentEvents.value = []
    timeline.value = []
    outline.value = null
    routes.value = []
    activeRouteIndex.value = 0
    pitfalls.value = []
    sources.value = []
  }

  function startResume() {
    isStreaming.value = true
    // Preserve existing state — resume appends to it
  }

  function addEvent(event: ParsedSSEEvent) {
    agentEvents.value.push(event)

    if (event.type === 'plan:day_update' && 'day_index' in event.data) {
      const dayData = event.data
      const existing = timeline.value.find(d => d.dayIndex === dayData.day_index)
      const spots = dayData.spots.map((s: any) => ({
        id: 0,
        dayIndex: dayData.day_index,
        orderIndex: 0,
        spotName: s.name,
        lng: s.lng || 0,
        lat: s.lat || 0,
        startTime: s.start_time,
        endTime: s.end_time,
        durationMinutes: s.duration_minutes,
        ticketPrice: '',
        crowdLevel: '',
        notes: s.notes || '',
      }))
      if (existing) {
        existing.spots = spots
      } else {
        timeline.value.push({
          dayIndex: dayData.day_index,
          dateLabel: `Day ${dayData.day_index}`,
          theme: '',
          spots,
          totalDuration: spots.reduce((sum, s) => sum + s.durationMinutes, 0),
          commuteTime: 0,
        })
      }
      timeline.value.sort((a, b) => a.dayIndex - b.dayIndex)
    }

    if (event.type === 'plan:sources') {
      sources.value = (event.data as PlanSourcesEvent).sources
    }

    if (event.type === 'plan:pitfalls') {
      pitfalls.value = (event.data as PlanPitfallsEvent).pitfalls
    }

    if (event.type === 'plan:outline') {
      outline.value = event.data as PlanOutlineEvent
      const data = event.data as PlanOutlineEvent
      if (data.routes && data.routes.length > 0) {
        routes.value = data.routes as unknown as RouteAlternative[]
      }
    }
  }

  function endStream() {
    isStreaming.value = false
  }

  function setCurrentPlan(plan: PlanTask) {
    currentPlan.value = plan
    timeline.value = plan.dayPlans || []
  }

  function setOutline(data: PlanOutlineEvent) {
    outline.value = data
  }

  function switchRoute(index: number) {
    activeRouteIndex.value = index
    const route = routes.value[index]
    if (route && route.days) {
      timeline.value = route.days.map(d => {
        const spots = (d.spots || []).map(s => ({
          id: 0,
          dayIndex: d.day_index,
          orderIndex: 0,
          spotName: s.name,
          lng: s.lng || 0,
          lat: s.lat || 0,
          startTime: s.start_time,
          endTime: s.end_time,
          durationMinutes: s.duration_minutes,
          ticketPrice: '',
          crowdLevel: '',
          notes: s.notes || '',
        }))
        return {
          dayIndex: d.day_index,
          dateLabel: `Day ${d.day_index}`,
          theme: d.theme || '',
          spots,
          totalDuration: spots.reduce((sum, s) => sum + s.durationMinutes, 0),
          commuteTime: 0,
        }
      })
    }
  }

  return {
    currentPlan,
    agentEvents,
    isStreaming,
    timeline,
    outline,
    routes,
    activeRouteIndex,
    pitfalls,
    sources,
    thoughtNodes,
    errors,
    startStream,
    startResume,
    addEvent,
    endStream,
    setCurrentPlan,
    setOutline,
    switchRoute,
  }
})
