export type SSEEventType =
  | 'agent:start'
  | 'agent:thought'
  | 'agent:tool_call'
  | 'agent:tool_result'
  | 'agent:end'
  | 'agent:error'
  | 'plan:outline'
  | 'plan:day_update'
  | 'plan:pitfalls'
  | 'plan:sources'
  | 'plan:metrics'
  | 'plan:complete'
  | 'system:heartbeat'
  | 'system:interrupt'
  | 'profile_done'
  | 'retrieval_started'
  | 'retrieval_done'
  | 'poi_normalize_started'
  | 'poi_normalize_done'
  | 'poi_scoring_done'
  | 'route_matrix_started'
  | 'route_matrix_progress'
  | 'route_matrix_done'
  | 'optimization_started'
  | 'optimization_progress'
  | 'audit_reject'
  | 'repair_started'
  | 'repair_done'
  | 'audit_pass'
  | 'polish_started'
  | 'final_result'
  | 'fallback_triggered'

export interface BaseSSEEvent {
  timestamp: number
}

export interface AgentStartEvent extends BaseSSEEvent {
  plan_id: string
  message: string
}

export interface AgentThoughtEvent extends BaseSSEEvent {
  node: string
  content: string
}

export interface AgentToolCallEvent extends BaseSSEEvent {
  node: string
  tool_name: string
  arguments: Record<string, unknown>
}

export interface AgentToolResultEvent extends BaseSSEEvent {
  node: string
  tool_name: string
  result_summary: string
  success: boolean
}

export interface AgentEndEvent extends BaseSSEEvent {
  plan_id: string
  summary: string
}

export interface AgentErrorEvent extends BaseSSEEvent {
  node: string
  error_type: string
  message: string
}

export interface PlanOutlineEvent extends BaseSSEEvent {
  destination: string
  days: number
  highlights: string[]
  daily_outlines: Array<{
    day_index: number
    theme: string
    spots_preview: string[]
  }>
  routes: Array<{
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
  }>
}

export interface PlanDayUpdateEvent extends BaseSSEEvent {
  day_index: number
  spots: Array<{
    name: string
    start_time: string
    end_time: string
    duration_minutes: number
    notes: string
  }>
  progress: string
}

export interface PlanSourcesEvent extends BaseSSEEvent {
  sources: Array<{
    query: string
    engine: string
    domains: string[]
  }>
}

export interface PlanPitfallsEvent extends BaseSSEEvent {
  pitfalls: Array<{
    spot_name: string
    warning: string
    tip: string
    severity: 'high' | 'medium' | 'low'
  }>
}

export interface PlanMetricsEvent extends BaseSSEEvent {
  metrics: {
    quality_score: number
    total_travel_minutes: number
    max_single_transfer_minutes: number
    must_visit_coverage: number
    opening_hour_conflicts: number
    daily_overtime_count: number
    route_compactness_score: number
    preference_match_score: number
  }
}

export interface OptimizerProgressEvent extends BaseSSEEvent {
  node: string
  message: string
  payload: Record<string, unknown>
}

export interface PlanCompleteEvent extends BaseSSEEvent {
  plan_id: string
  total_days: number
  spot_count: number
}

export interface SystemHeartbeatEvent extends BaseSSEEvent {}

export interface SystemInterruptEvent extends BaseSSEEvent {
  node: string
  question: string
  options: string[]
}

export type SSEEventData =
  | AgentStartEvent
  | AgentThoughtEvent
  | AgentToolCallEvent
  | AgentToolResultEvent
  | AgentEndEvent
  | AgentErrorEvent
  | PlanOutlineEvent
  | PlanDayUpdateEvent
  | PlanPitfallsEvent
  | PlanMetricsEvent
  | PlanSourcesEvent
  | PlanCompleteEvent
  | SystemHeartbeatEvent
  | SystemInterruptEvent
  | OptimizerProgressEvent

export interface ParsedSSEEvent {
  type: SSEEventType
  data: SSEEventData
}
