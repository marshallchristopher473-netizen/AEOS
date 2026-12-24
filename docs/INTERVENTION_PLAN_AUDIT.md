# Intervention plan audit logging (M4)

Status: **implemented and tested on synthetic data.** Plan auditing (migration
010) is on the staging database. Assessment auditing (migration 011) is not
applied there yet.

## What an audit row is

An audit row records **who did what to which record, and when**. AEOS stores
them in `public.audit_logs`. For a pilot handling education records, this is how
a school can answer "who created or changed this plan?" without trusting anyone's
memory.

## What is audited now

| Event | When it is written | `performed_by` | `metadata` (identifiers and enum values only) |
| --- | --- | --- | --- |
| `intervention_plan.create` | Every plan insert, through FastAPI **or** the Supabase data API | the plan's `created_by` (bound to the signed-in user by RLS, or set by the server) | `student_id`, `assessment_id`, `status`, `priority` |
| `intervention_plan.update` | Every plan update that changes `title`, `status`, `summary`, `priority`, `assessment_id` or `evidence_summary` | the signed-in member who made the change; for a service-role change, the plan's author with `actor_resolved: false` | `changed_fields`, `status_from`, `status_to`, `actor_resolved` |
| `intervention_plan.created_from_ai_feedback` | A plan created from teacher-approved AI feedback | the teacher who approved the feedback | `draft_id`, `decision_id`, `decision` |

Plan **title and summary text are never copied** into `audit_logs`. They can
describe a student, and the audit trail should not become a second copy of
student information.

## Guarantees and how each is proven

| Guarantee | Mechanism | Proof (PostgreSQL, `backend/tests/test_intervention_plan_audit_db.py`) |
| --- | --- | --- |
| No plan is saved without its audit row | `AFTER INSERT/UPDATE` triggers write the row in the same transaction | `test_plan_is_not_saved_when_its_audit_row_cannot_be_written`, with negative control `test_atomicity_negative_control_plan_saves_when_another_action_is_blocked` |
| Plan + provenance are all-or-nothing | `aeos_create_intervention_plan_from_ai_feedback()` writes both in one transaction | `test_plan_from_feedback_is_not_saved_when_its_provenance_row_fails` |
| Audit rows cannot be edited, even by the service role | `audit_logs_append_only` trigger | `test_no_role_can_rewrite_an_audit_row[*]`, negative control `test_append_only_negative_control_update_succeeds_without_the_trigger` |
| One approval → at most one plan, even under concurrent requests | partial unique index on the decision id | `test_one_provenance_row_per_decision_is_enforced_by_a_unique_index`, `test_second_request_for_the_same_decision_is_already_created` |
| The database re-checks approval (latest decision, accepted/revised, same teacher) | checks inside the function | `test_database_refuses_unapproved_or_foreign_requests[*]`, `test_an_earlier_approval_cannot_be_used_after_a_later_rejection` |
| Browsers cannot call the plan function | `EXECUTE` granted to `service_role` only | `test_client_roles_cannot_call_the_plan_function[anon/authenticated]` |

Mutations M23a–M23f remove each mechanism and confirm a test fails
([mutation contract](P0_MUTATION_VERIFICATION.md)).

## Assessments and results (migration 011)

The first staging check found that saving an assessment left no audit row.
Migration 011 closes that gap the same way as plans: database triggers, in the
same transaction, whichever path made the save.

| Event | `performed_by` | `metadata` |
| --- | --- | --- |
| `assessment.create` | the assessment's `created_by` | `student_id`, `status` |
| `assessment.update` | the signed-in member who made the change; for a service-role change, the author with `actor_resolved: false` | `student_id`, `status`, `changed_fields`, `actor_resolved`; plus `student_id_from` or `status_from` when those changed |
| `assessment_result.create` | the result's `created_by` | `student_id`, `assessment_id` |
| `assessment_result.update` | as for `assessment.update` | `student_id`, `assessment_id`, `changed_fields`, `actor_resolved`; plus `student_id_from` or `assessment_id_from` when those changed |

Titles, types, notes, responses, summaries and **scores** are never copied. A
result's `status` is free text in the database, so its value is left out too;
`changed_fields` still shows that it changed.

Proof: `backend/tests/test_assessment_audit_db.py`, and mutations M24a–M24f.

Migration 011 does not write rows for records saved before it was applied. A
row added later would claim an event nobody recorded at the time.

## Who can read it

`GET /intervention-plans/{plan_id}/audit-events` (organization admins only;
teachers and support staff get 403, another organization's plan gets 404). The
plan page shows an **Audit history** section to admins and hides it for
everyone else. The database read policy on `audit_logs` (migration 002) also
allows org admins only.

## Deletes and direct student writes (migration 012)

Every delete of a record, including rows removed by a cascade, writes a
`<entity>.delete` audit row in the same transaction. Metadata holds identifiers
only. A student inserted or changed through the Supabase data API is audited
too. Removing a whole organization removes its audit trail with it.

## Not covered yet (known gaps)

| Gap | Why it is deferred | Gate |
| --- | --- | --- |
| Assessment and result **reads** are not audited | Student reads are audited by the application; these are not yet. | Same gate as plan reads |
| Assessment and result audit rows have **no screen** | Admins can read them only through the database read policy; the Audit history section covers plans only. | When a pilot admin needs it |
| Plan **reads** are not audited | Student reads are audited by the application; plan reads are not yet. | Decide with the pilot's data-use agreement |
| `audit_logs` rows can still be **deleted** by the service role | Needed for organization offboarding (`ON DELETE CASCADE`) and retention. Clients have no DELETE policy. | Retention policy in M6 |
| A school or AI draft deleted with **no signed-in member** is not recorded | There is no user to attribute it to. Clients cannot do this; only the service role or SQL console can. | Retention policy in M6 |
| A student **inserted by a service-role script** is not audited | The API writes `student.create` itself; the trigger covers signed-in members. | Before any bulk import |
| Migration 012 is not on staging | Staging has 001–011. 012 has run only in tests. | Apply it after the pull request merges ([runbook](STAGING_DEPLOY.md)) |
