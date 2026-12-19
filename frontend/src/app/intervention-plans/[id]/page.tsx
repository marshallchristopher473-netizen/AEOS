'use client';

import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useEffect, useState } from 'react';

import { InterventionPlan, formatPlanLabel, getInterventionPlan } from '@/lib/interventionPlans';

export default function InterventionPlanDetailPage() {
  const params = useParams<{ id: string }>();
  const [plan, setPlan] = useState<InterventionPlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!params?.id) return;
    const controller = new AbortController();
    const loadPlan = async () => {
      try {
        const data = await getInterventionPlan(params.id, controller.signal);
        if (!controller.signal.aborted) setPlan(data);
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : 'Unable to load this intervention plan.');
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    };

    loadPlan();
    return () => controller.abort();
  }, [params?.id]);

  if (loading) {
    return <main className="page-shell"><p>Loading intervention plan…</p></main>;
  }

  if (error || !plan) {
    return (
      <main className="page-shell">
        <div role="alert" className="error">{error || 'Intervention plan not found.'}</div>
        <Link href="/intervention-plans" className="secondary-btn">Back to intervention plans</Link>
      </main>
    );
  }

  return (
    <main className="page-shell">
      <div className="topbar">
        <h1>{plan.title}</h1>
        <div className="button-row">
          <Link href={`/students/${encodeURIComponent(plan.student_id)}`} className="secondary-btn">
            View student
          </Link>
          <Link href="/intervention-plans" className="secondary-btn">Back to intervention plans</Link>
        </div>
      </div>

      <div className="card">
        <div className="detail-grid">
          <div className="meta-box"><strong>Status</strong><br />{formatPlanLabel(plan.status)}</div>
          <div className="meta-box"><strong>Priority</strong><br />{formatPlanLabel(plan.priority)}</div>
          <div className="meta-box">
            <strong>Linked assessment</strong><br />
            {plan.assessment_id ? (
              <Link href={`/assessments/${encodeURIComponent(plan.assessment_id)}`}>Open assessment</Link>
            ) : '—'}
          </div>
          <div className="meta-box"><strong>Created</strong><br />{plan.created_at || '—'}</div>
        </div>

        <section className="review-section">
          <h2>Summary</h2>
          <p className="review-text">{plan.summary || 'No summary recorded.'}</p>
        </section>
      </div>
    </main>
  );
}
