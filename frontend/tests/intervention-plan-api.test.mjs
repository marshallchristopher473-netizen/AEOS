import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { stripTypeScriptTypes } from 'node:module';
import test from 'node:test';
import vm from 'node:vm';

// Stands in for the Supabase browser client: the bearer token comes from its
// session, never from storage the application manages itself.
function supabaseSession(context, token) {
  return new vm.SyntheticModule(['getSupabaseBrowserClient'], function () {
    this.setExport('getSupabaseBrowserClient', () => ({
      auth: { getSession: async () => ({ data: { session: token ? { access_token: token } : null }, error: null }) },
    }));
  }, { context });
}

// Executes the production TypeScript request module without a test dependency.
// These are transport-contract tests; they do not render React or test live auth.
async function client({ base, token = 'synthetic-session', reply } = {}) {
  const requests = [];
  const context = vm.createContext({
    process: { env: { NEXT_PUBLIC_API_URL: base } },
    window: {},
    fetch: async (url, options) => {
      requests.push({ url, options });
      return reply ? reply(url, options) : Response.json({ id: 'synthetic-plan' }, { status: 201 });
    },
  });
  const modules = new Map();
  for (const name of ['api', 'interventionPlans']) {
    const source = await readFile(new URL(`../src/lib/${name}.ts`, import.meta.url), 'utf8');
    modules.set(name, new vm.SourceTextModule(stripTypeScriptTypes(source), { context }));
  }
  const session = supabaseSession(context, token);
  await modules.get('interventionPlans').link((specifier) => {
    if (specifier === '@/lib/supabase/client') return session;
    assert.equal(specifier, './api');
    return modules.get('api');
  });
  await modules.get('interventionPlans').evaluate();
  return { plans: modules.get('interventionPlans').namespace, requests };
}

const draft = {
  student_id: 'student-a',
  assessment_id: null,
  title: 'Synthetic reading support',
  status: 'draft',
  summary: null,
  priority: 'medium',
};

test('create posts only teacher-entered fields through the shared bearer client', async () => {
  const { plans, requests } = await client();
  await plans.createInterventionPlan(draft);

  assert.equal(requests.length, 1);
  assert.equal(requests[0].url, '/api/intervention-plans');
  assert.equal(requests[0].options.method, 'POST');
  assert.equal(requests[0].options.headers.Authorization, 'Bearer synthetic-session');
  const body = JSON.parse(requests[0].options.body);
  // Empty optional fields are omitted, and tenant or author fields are never sent.
  assert.deepEqual(body, {
    student_id: 'student-a', title: 'Synthetic reading support', status: 'draft', priority: 'medium',
  });
});

test('create keeps a linked assessment and summary when given', async () => {
  const { plans, requests } = await client();
  await plans.createInterventionPlan({ ...draft, assessment_id: 'assessment-a', summary: 'Synthetic notes' });

  const body = JSON.parse(requests[0].options.body);
  assert.equal(body.assessment_id, 'assessment-a');
  assert.equal(body.summary, 'Synthetic notes');
  assert.ok(!('organization_id' in body));
  assert.ok(!('created_by' in body));
});

test('reads share the configured API base and plan IDs are encoded', async () => {
  const { plans, requests } = await client({
    base: 'https://synthetic.example/api/',
    reply: () => Response.json([]),
  });
  await plans.listInterventionPlans();
  await plans.getInterventionPlan('id/with?reserved&other=tenant');

  assert.deepEqual(requests.map(({ url }) => url), [
    'https://synthetic.example/api/intervention-plans',
    'https://synthetic.example/api/intervention-plans/id%2Fwith%3Freserved%26other%3Dtenant',
  ]);
});

test('a backend rejection surfaces as an error, not a created plan', async () => {
  const { plans } = await client({
    reply: () => Response.json({ detail: 'Student not found' }, { status: 404 }),
  });
  await assert.rejects(plans.createInterventionPlan(draft), { message: 'Student not found', status: 404 });
});

test('student pages only show that student’s plans', async () => {
  const { plans } = await client();
  const rows = [
    { id: 'p1', student_id: 'student-a' },
    { id: 'p2', student_id: 'student-b' },
    { id: 'p3', student_id: 'student-a' },
  ];
  assert.deepEqual(plans.plansForStudent(rows, 'student-a').map(({ id }) => id), ['p1', 'p3']);
  assert.deepEqual(plans.plansForStudent(rows, 'student-c'), []);
});

test('frontend status and priority options match the backend contract', async () => {
  const { plans } = await client();
  const backend = await readFile(new URL('../../backend/app/api/intervention_plans.py', import.meta.url), 'utf8');
  const literal = (name) => [...backend.match(new RegExp(`${name} = Literal\\[([^\\]]+)\\]`))[1].matchAll(/"([^"]+)"/g)]
    .map((match) => match[1]);

  assert.deepEqual([...plans.PLAN_STATUSES], literal('InterventionPlanStatus'));
  assert.deepEqual([...plans.PLAN_PRIORITIES], literal('InterventionPlanPriority'));
  for (const status of plans.CREATABLE_PLAN_STATUSES) assert.ok(plans.PLAN_STATUSES.includes(status));
});

test('audit history is read from the plan-scoped endpoint with an encoded ID', async () => {
  const { plans, requests } = await client({ reply: () => Response.json([]) });
  await plans.listPlanAuditEvents('plan/a?b');

  assert.equal(requests[0].url, '/api/intervention-plans/plan%2Fa%3Fb/audit-events');
  assert.equal(requests[0].options.headers.Authorization, 'Bearer synthetic-session');
});

test('audit events are described from identifiers and enum values only', async () => {
  const { plans } = await client();
  const event = (action, metadata = {}) => ({ id: 'e', action, performed_by: 'u', metadata, created_at: null });

  assert.equal(plans.describeAuditEvent(event('intervention_plan.create')), 'Plan created');
  assert.equal(
    plans.describeAuditEvent(event('intervention_plan.created_from_ai_feedback', { decision: 'revised' })),
    'Created from teacher-approved AI feedback (revised)',
  );
  assert.equal(
    plans.describeAuditEvent(event('intervention_plan.update', {
      changed_fields: ['status', 'title'], status_from: 'draft', status_to: 'active',
    })),
    'Updated: status, title (Draft → Active)',
  );
  assert.equal(
    plans.describeAuditEvent(event('intervention_plan.update', {
      changed_fields: ['priority'], status_from: 'draft', status_to: 'draft',
    })),
    'Updated: priority',
  );
  assert.equal(plans.describeAuditEvent(event('something.else')), 'something.else');
});
