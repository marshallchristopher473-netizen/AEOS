'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';

import { InterventionPlan, formatPlanLabel, listInterventionPlans } from '@/lib/interventionPlans';

export default function InterventionPlansPage() {
  const [plans, setPlans] = useState<InterventionPlan[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    const loadPlans = async () => {
      try {
        const data = await listInterventionPlans(controller.signal);
        if (!controller.signal.aborted) setPlans(data);
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : 'Unable to load intervention plans.');
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    };

    loadPlans();
    return () => controller.abort();
  }, []);

  return (
    <main className="page-shell">
      <div className="topbar">
        <h1>Intervention plans</h1>
        <div className="button-row">
          <Link href="/intervention-plans/new" className="primary-btn">+ New plan</Link>
        </div>
      </div>

      {error ? <div role="alert" className="error">{error}</div> : null}

      <div className="card">
        {loading ? (
          <p>Loading intervention plans…</p>
        ) : error ? <p>Intervention plans could not be loaded.</p> : plans.length === 0 ? (
          <div className="empty-state">No intervention plans yet.</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Title</th>
                <th>Status</th>
                <th>Priority</th>
                <th>Student</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {plans.map((plan) => (
                <tr key={plan.id}>
                  <td>{plan.title}</td>
                  <td>{formatPlanLabel(plan.status)}</td>
                  <td>{formatPlanLabel(plan.priority)}</td>
                  <td>
                    <Link href={`/students/${encodeURIComponent(plan.student_id)}`}>View student</Link>
                  </td>
                  <td>
                    <Link href={`/intervention-plans/${encodeURIComponent(plan.id)}`} className="ghost-btn">
                      Open
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </main>
  );
}
