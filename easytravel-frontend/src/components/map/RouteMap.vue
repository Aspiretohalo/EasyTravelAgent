<template>
  <div class="route-map glass-panel" ref="mapContainer">
    <div v-if="!loaded" class="route-map__loading">
      <div class="route-map__spinner"></div>
      <span>加载地图...</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick } from 'vue'
import type { DayPlan, RouteNode } from '@/types/plan'

const props = defineProps<{ days: DayPlan[] }>()

const PALETTE = [
  { bg: '#6366f1', line: '#818cf8', shadow: 'rgba(99,102,241,0.35)' },
  { bg: '#f59e0b', line: '#fbbf24', shadow: 'rgba(245,158,11,0.35)' },
  { bg: '#10b981', line: '#34d399', shadow: 'rgba(16,185,129,0.35)' },
  { bg: '#ec4899', line: '#f472b6', shadow: 'rgba(236,72,153,0.35)' },
  { bg: '#06b6d4', line: '#22d3ee', shadow: 'rgba(6,182,212,0.35)' },
  { bg: '#8b5cf6', line: '#a78bfa', shadow: 'rgba(139,92,246,0.35)' },
  { bg: '#f97316', line: '#fb923c', shadow: 'rgba(249,115,22,0.35)' },
]

const AMAP_KEY = import.meta.env.VITE_AMAP_KEY || ''
const AMAP_SEC = import.meta.env.VITE_AMAP_SECURITY_CODE || ''

const mapContainer = ref<HTMLElement>()
const loaded = ref(false)
let mapInstance: any = null
let mapOverlays: any[] = []

function loadAMapScript(): Promise<void> {
  return new Promise((resolve, reject) => {
    if (!AMAP_KEY) { reject(new Error('VITE_AMAP_KEY not configured')); return }
    if ((window as any).AMap) { resolve(); return }
    if (AMAP_SEC) {
      (window as any)._AMapSecurityConfig = { securityJsCode: AMAP_SEC }
    }
    const script = document.createElement('script')
    script.src = `https://webapi.amap.com/maps?v=2.0&key=${AMAP_KEY}`
    script.onload = () => resolve()
    script.onerror = () => reject(new Error('AMap script load failed'))
    document.head.appendChild(script)
  })
}

function createMarkerContent(spot: RouteNode & { globalIndex: number }, color: typeof PALETTE[0]) {
  const num = spot.globalIndex
  const name = spot.spotName
  const time = spot.startTime ? `${spot.startTime}-${spot.endTime || ''}` : ''
  return `
    <div style="
      display:flex;align-items:center;gap:8px;
      background:rgba(255,255,255,0.95);backdrop-filter:blur(8px);
      border-radius:12px;padding:6px 12px 6px 6px;
      box-shadow:0 4px 16px ${color.shadow}, 0 1px 3px rgba(0,0,0,0.08);
      border:1.5px solid ${color.line};white-space:nowrap;
      font-family:system-ui,-apple-system,sans-serif;
    ">
      <span style="
        display:flex;align-items:center;justify-content:center;
        width:28px;height:28px;border-radius:50%;
        background:linear-gradient(135deg,${color.bg},${color.line});
        color:#fff;font-weight:700;font-size:13px;
        box-shadow:0 2px 8px ${color.shadow};
        flex-shrink:0;
      ">${num}</span>
      <span style="display:flex;flex-direction:column;gap:0px;">
        <span style="font-size:13px;font-weight:600;color:#1e293b;">${name}</span>
        ${time ? `<span style="font-size:11px;color:#94a3b8;">${time}</span>` : ''}
      </span>
    </div>
  `
}

async function initMap() {
  if (!mapContainer.value) return
  await loadAMapScript()
  const AMap = (window as any).AMap

  // Collect spots to compute center
  const allSpots: Array<RouteNode & { globalIndex: number; dayColor: typeof PALETTE[0] }> = []
  let idx = 0
  props.days.forEach((d, di) => {
    (d.spots || []).forEach(s => {
      if (s.lng && s.lat) {
        idx++
        allSpots.push({ ...s, globalIndex: idx, dayColor: PALETTE[di % PALETTE.length] })
      }
    })
  })

  // Center on first spot with coordinates
  let initCenter: [number, number] = [120.155, 30.274]
  if (allSpots.length > 0) {
    const first = allSpots[0]
    initCenter = [first.lng, first.lat]
  }

  mapInstance = new AMap.Map(mapContainer.value, {
    center: initCenter,
    zoom: 12,
    mapStyle: 'amap://styles/normal',
    resizeEnable: true,
  })

  loaded.value = true
  await nextTick()
  mapInstance.resize()
  renderMarkers()
}

function renderMarkers() {
  if (!mapInstance) return
  const AMap = (window as any).AMap

  mapOverlays.forEach(o => { try { mapInstance.remove(o) } catch {} })
  mapOverlays = []

  // Flatten all spots with global index
  let globalIdx = 0
  const allSpots: Array<RouteNode & { globalIndex: number; dayColor: typeof PALETTE[0] }> = []
  props.days.forEach((d, di) => {
    (d.spots || []).forEach(s => {
      if (s.lng && s.lat) {
        globalIdx++
        allSpots.push({ ...s, globalIndex: globalIdx, dayColor: PALETTE[di % PALETTE.length] })
      }
    })
  })

  if (allSpots.length === 0) return

  // Create markers
  allSpots.forEach(spot => {
    const color = spot.dayColor
    const content = createMarkerContent(spot, color)

    const marker = new AMap.Marker({
      position: [spot.lng, spot.lat],
      content: content,
      offset: new AMap.Pixel(-60, -40),
      zIndex: 100 + spot.globalIndex,
    })
    marker.setMap(mapInstance)
    mapOverlays.push(marker)

    marker.on('click', () => {
      const info = new AMap.InfoWindow({
        content: `<div style="padding:8px 12px;font-size:13px;">
          <strong>${spot.spotName}</strong>
          ${spot.startTime ? `<br/>${spot.startTime}-${spot.endTime || ''}` : ''}
          ${spot.durationMinutes ? `<br/>${spot.durationMinutes}分钟` : ''}
          ${spot.notes ? `<br/>${spot.notes}` : ''}
        </div>`,
        offset: new AMap.Pixel(0, -50),
      })
      info.open(mapInstance, [spot.lng, spot.lat])
    })
  })

  // Draw polylines per day
  props.days.forEach((d, di) => {
    const daySpots = (d.spots || []).filter(s => s.lng && s.lat)
    if (daySpots.length < 2) return

    const color = PALETTE[di % PALETTE.length]
    const path = daySpots.map(s => [s.lng, s.lat])

    // Dashed guide line
    const polyline = new AMap.Polyline({
      path,
      strokeColor: color.line,
      strokeWeight: 3,
      strokeOpacity: 0.5,
      strokeStyle: 'dashed',
      lineJoin: 'round',
      showDir: true,
    })
    polyline.setMap(mapInstance)
    mapOverlays.push(polyline)

    // Solid thin line on top
    const polylineSolid = new AMap.Polyline({
      path,
      strokeColor: color.bg,
      strokeWeight: 1.5,
      strokeOpacity: 0.7,
      lineJoin: 'round',
    })
    polylineSolid.setMap(mapInstance)
    mapOverlays.push(polylineSolid)
  })

  // Fit all markers in view — call after a frame to ensure map is ready
  requestAnimationFrame(() => {
    mapInstance.setFitView(null, false, [80, 80, 80, 80])
  })
}

onMounted(async () => {
  await nextTick()
  try { await initMap() } catch (e) { console.warn('Map init failed:', e) }
})

watch(() => props.days, () => {
  nextTick(renderMarkers)
}, { deep: true })

function focusOn(lng: number, lat: number) {
  if (!mapInstance) return
  mapInstance.setZoomAndCenter(15, [lng, lat])
}

defineExpose({ focusOn })
</script>

<style scoped>
.route-map {
  width: 100%;
  min-height: 420px;
  overflow: hidden;
  padding: 0;
  border-radius: var(--radius-lg, 16px);
  position: relative;
}

.route-map__loading {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  color: #94a3b8;
  font-size: 14px;
}

.route-map__spinner {
  width: 32px;
  height: 32px;
  border: 3px solid rgba(99,102,241,0.15);
  border-top-color: #6366f1;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin { to { transform: rotate(360deg); } }
</style>
