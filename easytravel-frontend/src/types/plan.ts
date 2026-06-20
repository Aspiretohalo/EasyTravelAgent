export interface PlanTask {
  id: number
  planId: string
  destination: string
  days: number
  tags: string[]
  avoidTags: string[]
  status: PlanStatus
  statusLabel: string
  outline: PlanOutline | null
  agentEvents?: Array<{ type: string; data: Record<string, unknown> }>
  dayPlans: DayPlan[]
  routes: RouteAlternative[]
  auditReport?: AuditReport | null
  metrics?: PlanQualityMetrics | null
  strategy?: 'llm' | 'geo' | 'optimizer'
  activeRouteIndex: number
  feedback: string
  errorMessage: string
  createdAt: string
  updatedAt: string
}

export interface PlanOutline {
  title: string
  highlights: string[]
  dailyOutlines?: DailyOutline[]
}

export interface DailyOutline {
  dayIndex: number
  theme: string
  spotCount: number
  preview: string
}

export interface DayPlan {
  dayIndex: number
  dateLabel: string
  theme: string
  spots: RouteNode[]
  totalDuration: number
  commuteTime: number
}

export interface RouteNode {
  id: number
  dayIndex: number
  orderIndex: number
  spotName: string
  lng: number
  lat: number
  startTime: string
  endTime: string
  durationMinutes: number
  ticketPrice: string
  crowdLevel: string
  notes: string
}

export interface RouteAlternative {
  style: string
  tagline: string
  highlights: string[]
  days: Array<{
    day_index: number
    theme: string
    spots: Array<{
      name: string
      start_time: string
      end_time: string
      duration_minutes: number
      notes: string
      lng?: number
      lat?: number
    }>
  }>
}

export interface AuditReport {
  status: 'PASS' | 'REJECT'
  score: number
  errors: Array<{
    type: string
    severity: 'LOW' | 'MEDIUM' | 'HIGH'
    message: string
    day?: number
  }>
}

export interface PlanQualityMetrics {
  quality_score: number
  total_travel_minutes: number
  max_single_transfer_minutes: number
  must_visit_coverage: number
  opening_hour_conflicts: number
  daily_overtime_count: number
  route_compactness_score: number
  preference_match_score: number
}

export type PlanStatus =
  | 'CREATED'
  | 'PROFILING'
  | 'RETRIEVING'
  | 'NORMALIZING_POI'
  | 'BUILDING_ROUTE_MATRIX'
  | 'OPTIMIZING_ROUTE'
  | 'AUDITING'
  | 'REPAIRING'
  | 'PENDING_APPROVAL'
  | 'POLISHING'
  | 'FINISHED'
  | 'FAILED'
  | 'FALLBACK'
  | 'DRAFT'
  | 'IN_PROGRESS'
  | 'COMPLETED'

export interface PlanCreateRequest {
  destination: string
  days: number
  tags: string[]
  avoid: string[]
}
