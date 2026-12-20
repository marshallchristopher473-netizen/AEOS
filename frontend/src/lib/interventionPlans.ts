import { apiFetch } from './api';

// Mirrors InterventionPlanStatus / InterventionPlanPriority in
// backend/app/api/intervention_plans.py. The backend rejects anything else.
export const PLAN_STATUSES = ['draft', 'active', 'completed', 'archived'] as const;
export const PLAN_PRIORITIES = ['low', 'medium', 'high'] as const;

// A new plan starts as a draft for teacher review, or is put into use at once.
// Completing or archiving a plan needs an update endpoint that does not exist yet.
export const CREATABLE_PLAN_STATUSES = ['draft', 'active'] as const;

export type PlanStatus = (typeof PLAN_STATUSES)[number];
export type PlanPriority = (typeof PLAN_PRIORITIES)[number];

export type InterventionPlan = {
  id: string;
  organization_id: string;
  student_id: string;
  assessment_id: string | null;
  created_by: string;
  title: string;
  status: string;
  summary: string | null;
  priority: string;
  created_at: string | null;
  updated_at: string | null;
};

// organization_id and created_by are never sent: the backend derives both
// from the signed-in teacher.
export type InterventionPlanDraft = {
  student_id: string;
  assessment_id: string | null;
  title: string;
  status: (typeof CREATABLE_PLAN_STATUSES)[number];
  summary: string | null;
  priority: PlanPriority;
};

export function createInterventionPlan(draft: InterventionPlanDraft) {
  const { assessment_id, summary, ...required } = draft;
  return apiFetch<InterventionPlan>('/intervention-plans', {
    method: 'POST',
    body: JSON.stringify({
      ...required,
      ...(assessment_id ? { assessment_id } : {}),
      ...(summary ? { summary } : {}),
    }),
  });
}

export function listInterventionPlans(signal?: AbortSignal) {
  return apiFetch<InterventionPlan[]>('/intervention-plans', { signal });
}

export function getInterventionPlan(id: string, signal?: AbortSignal) {
  return apiFetch<InterventionPlan>(`/intervention-plans/${encodeURIComponent(id)}`, { signal });
}

export function plansForStudent(plans: InterventionPlan[], studentId: string) {
  return plans.filter((plan) => plan.student_id === studentId);
}

export function formatPlanLabel(value: string) {
  return value ? value.charAt(0).toUpperCase() + value.slice(1) : '—';
}
