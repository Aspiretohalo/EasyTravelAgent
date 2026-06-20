import client from './client'
import type { PlanTask, PlanCreateRequest } from '@/types/plan'

export const getPlan = (planId: string) =>
  client.get<PlanTask>(`/plan/${planId}`)

export const listHistory = () =>
  client.get<PlanTask[]>('/plan/history')

export const deletePlan = (planId: string) =>
  client.delete(`/plan/${planId}`)

export const resumePlan = (planId: string, feedback: string) =>
  client.put('/plan/resume', { planId, feedback })

export const createPlan = (data: PlanCreateRequest) =>
  client.post<PlanTask>('/plan', data)

export const savePlanResult = (data: {
  planId: string
  destination: string
  days: number
  tags: string[]
  avoid: string[]
  outline?: Record<string, unknown>
  agentEvents?: Array<{ type: string; data: Record<string, unknown> }>
  dayPlans: Array<{
    dayIndex: number
    dateLabel?: string
    theme?: string
    spots: Array<{
      name: string
      startTime?: string
      endTime?: string
      durationMinutes?: number
      ticketPrice?: string
      crowdLevel?: string
      notes?: string
    }>
    totalDuration?: number
  }>
}) => client.post('/plan', data)
