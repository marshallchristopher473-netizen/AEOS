'use client';

import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useEffect, useState } from 'react';

import { apiFetch } from '@/lib/api';
import {
  InterventionPlan,
  formatPlanLabel,
  listInterventionPlans,
  plansForStudent,
} from '@/lib/interventionPlans';

type Student = {
  id: string;
  first_name: string;
  last_name: string;
  student_number?: string | null;
  grade_level?: string | null;
  iep_status?: boolean;
  birth_date?: string | null;
  organization_id?: string;
  created_at?: string | null;
  updated_at?: string | null;
};

export default function StudentDetailPage() {
  const params = useParams<{ id: string }>();
  const [student, setStudent] = useState<Student | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [plans, setPlans] = useState<InterventionPlan[]>([]);
  const [plansError, setPlansError] = useState('');

  useEffect(() => {
    const loadStudent = async () => {
      try {
        setStudent(await apiFetch<Student>(`/students/${encodeURIComponent(params.id)}`));
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to load student details.');
      } finally {
        setLoading(false);
      }
    };

    if (params?.id) {
      loadStudent();
    }
  }, [params?.id]);

  useEffect(() => {
    if (!params?.id) return;
    const controller = new AbortController();
    listInterventionPlans(controller.signal)
      .then((rows) => {
        if (!controller.signal.aborted) setPlans(plansForStudent(rows, params.id));
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setPlansError(err instanceof Error ? err.message : 'Unable to load intervention plans.');
        }
      });
    return () => controller.abort();
  }, [params?.id]);

  if (loading) {
    return <main className="page-shell"><p>Loading student…</p></main>;
  }

  if (error) {
    return (
      <main className="page-shell">
        <div className="error">{error}</div>
        <Link href="/students" className="secondary-btn">Back to students</Link>
      </main>
    );
  }

  if (!student) {
    return <main className="page-shell">Student not found.</main>;
  }

  return (
    <main className="page-shell">
      <div className="topbar">
        <h1>{student.first_name} {student.last_name}</h1>
        <div className="button-row">
          <Link href="/students" className="secondary-btn">Back to students</Link>
        </div>
      </div>

      <div className="card">
        <div className="detail-grid">
          <div className="meta-box"><strong>Student #</strong><br />{student.student_number || '—'}</div>
          <div className="meta-box"><strong>Grade</strong><br />{student.grade_level || '—'}</div>
          <div className="meta-box"><strong>IEP</strong><br />{student.iep_status ? 'Yes' : 'No'}</div>
          <div className="meta-box"><strong>Birth date</strong><br />{student.birth_date || '—'}</div>
        </div>
      </div>

      <div className="card review-section">
        <div className="topbar">
          <h2>Intervention plans</h2>
          <Link
            href={`/intervention-plans/new?student_id=${encodeURIComponent(student.id)}`}
            className="primary-btn"
          >
            + New plan
          </Link>
        </div>
        {plansError ? (
          <div role="alert" className="error">{plansError}</div>
        ) : plans.length === 0 ? (
          <div className="empty-state">No intervention plans for this student yet.</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Title</th>
                <th>Status</th>
                <th>Priority</th>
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
