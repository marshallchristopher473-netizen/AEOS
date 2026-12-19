'use client';

import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { FormEvent, Suspense, useEffect, useMemo, useState } from 'react';

import { apiFetch } from '@/lib/api';
import { Assessment, listAssessments } from '@/lib/assessments';
import {
  CREATABLE_PLAN_STATUSES,
  InterventionPlanDraft,
  PLAN_PRIORITIES,
  PlanPriority,
  createInterventionPlan,
  formatPlanLabel,
} from '@/lib/interventionPlans';

type StudentOption = {
  id: string;
  first_name: string;
  last_name: string;
};

function isOneOf<T extends string>(options: readonly T[], value: string): value is T {
  return (options as readonly string[]).includes(value);
}

function NewInterventionPlanForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [students, setStudents] = useState<StudentOption[]>([]);
  const [assessments, setAssessments] = useState<Assessment[]>([]);
  const [studentId, setStudentId] = useState(searchParams.get('student_id') ?? '');
  const [loading, setLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    const loadOptions = async () => {
      try {
        const [studentRows, assessmentRows] = await Promise.all([
          apiFetch<StudentOption[]>('/students', { signal: controller.signal }),
          listAssessments(controller.signal),
        ]);
        if (controller.signal.aborted) return;
        setStudents(studentRows);
        setAssessments(assessmentRows);
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : 'Unable to load students.');
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    };

    loadOptions();
    return () => controller.abort();
  }, []);

  const studentAssessments = useMemo(
    () => assessments.filter((assessment) => assessment.student_id === studentId),
    [assessments, studentId],
  );

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');

    const form = new FormData(event.currentTarget);
    const status = String(form.get('status') || 'draft');
    const priority = String(form.get('priority') || 'medium');
    const title = String(form.get('title') || '').trim();

    if (!studentId) {
      setError('Choose a student for this plan.');
      return;
    }
    if (!title) {
      setError('Give the plan a title.');
      return;
    }
    if (!isOneOf(CREATABLE_PLAN_STATUSES, status) || !isOneOf<PlanPriority>(PLAN_PRIORITIES, priority)) {
      setError('Please check the values and try again.');
      return;
    }

    const draft: InterventionPlanDraft = {
      student_id: studentId,
      assessment_id: String(form.get('assessment_id') || '') || null,
      title,
      status,
      summary: String(form.get('summary') || '').trim() || null,
      priority,
    };

    setIsSubmitting(true);
    try {
      const plan = await createInterventionPlan(draft);
      router.push(`/intervention-plans/${encodeURIComponent(plan.id)}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create the intervention plan.');
      setIsSubmitting(false);
    }
  }

  if (loading) {
    return <p>Loading students…</p>;
  }

  if (students.length === 0 && !error) {
    return (
      <div className="empty-state">
        Add a student before creating an intervention plan.{' '}
        <Link href="/students/new">Add a student</Link>
      </div>
    );
  }

  return (
    <>
      {error ? <div role="alert" className="error">{error}</div> : null}

      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="field">
              <label htmlFor="student_id">Student</label>
              <select
                id="student_id"
                name="student_id"
                required
                value={studentId}
                onChange={(event) => setStudentId(event.target.value)}
              >
                <option value="">Choose a student</option>
                {students.map((student) => (
                  <option key={student.id} value={student.id}>
                    {student.last_name}, {student.first_name}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="assessment_id">Linked assessment (optional)</label>
              <select id="assessment_id" name="assessment_id" defaultValue="" key={studentId} disabled={!studentId}>
                <option value="">None</option>
                {studentAssessments.map((assessment) => (
                  <option key={assessment.id} value={assessment.id}>{assessment.title}</option>
                ))}
              </select>
            </div>
            <div className="field" style={{ gridColumn: '1 / -1' }}>
              <label htmlFor="title">Title</label>
              <input id="title" name="title" required maxLength={200} />
            </div>
            <div className="field">
              <label htmlFor="priority">Priority</label>
              <select id="priority" name="priority" defaultValue="medium">
                {PLAN_PRIORITIES.map((value) => (
                  <option key={value} value={value}>{formatPlanLabel(value)}</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="status">Status</label>
              <select id="status" name="status" defaultValue="draft">
                <option value="draft">Draft (for review)</option>
                <option value="active">Active (in use now)</option>
              </select>
            </div>
            <div className="field" style={{ gridColumn: '1 / -1' }}>
              <label htmlFor="summary">Summary</label>
              <textarea id="summary" name="summary" rows={5} />
            </div>
          </div>

          <div className="button-row" style={{ marginTop: 20 }}>
            <button type="submit" className="primary-btn" disabled={isSubmitting}>
              {isSubmitting ? 'Saving…' : 'Create plan'}
            </button>
            <Link href="/intervention-plans" className="ghost-btn">Cancel</Link>
          </div>
        </form>
      </div>
    </>
  );
}

export default function NewInterventionPlanPage() {
  return (
    <main className="page-shell">
      <div className="topbar">
        <h1>New intervention plan</h1>
        <div className="button-row">
          <Link href="/intervention-plans" className="secondary-btn">Back to intervention plans</Link>
        </div>
      </div>
      <p>Use synthetic or de-identified details only during the pilot.</p>
      <Suspense fallback={<p>Loading…</p>}>
        <NewInterventionPlanForm />
      </Suspense>
    </main>
  );
}
