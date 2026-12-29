# P0 security mutation verification

This document records how the AEOS P0 multi-tenant security boundary is
verified, what the verification covers, and what it deliberately does not
cover. It is a method record, not a claim of certification. A separate
reviewer must reproduce it independently before P0 can be closed.

The independent reproduction against `main` @ `b9c68aa` — exact SHA,
environment, results and accepted scope boundaries — is recorded in
[`P0_VERIFICATION_RECORD.md`](P0_VERIFICATION_RECORD.md).

## Why mutation testing is the gate

A green security suite proves nothing on its own. The specific failure this
repository guards against is a regression that leaves a policy's *name* intact
while removing its effect — `students_select` becoming `USING (true)`.
`test_security_artifacts.py` asserts `"CREATE POLICY students_select" in sql`,
which such a regression satisfies exactly. Only executing a broken copy and
watching the suite fail distinguishes a suite that tests something from one
that does not.

## What counts as a killed mutation

A mutation is **KILLED** only when the mutated tree still builds and a *test
assertion* fails. The following are explicitly **not** kills, and are reported
as `INVALID MUTATION` instead:

- syntax errors and byte-compilation failures
- import errors and collection errors
- missing dependencies
- database connection failures
- migration failures
- mutation-harness errors (including stale anchors)

Every mutant therefore passes a validity precheck before any test runs:

| Target | Precheck |
| --- | --- |
| Python (`*.py`) | `compileall` the tree, then import `app.main` |
| SQL migration (`*.sql`) | apply shim + migrations 001–005 to a scratch database; every statement must succeed |
| Frontend (`*.ts`) | textual substitution only; no build step in this harness |

Each mutant is then run against the smallest relevant security subset **and**
against the complete suite, so an interaction failure cannot hide.

## Running the verification

```bash
# 1. Disposable PostgreSQL 16 or 17, never a production database
export AEOS_TEST_DATABASE_URL=postgresql://postgres@localhost:5432/postgres
export AEOS_EXPECT_PG_MAJOR=17   # optional locally; fails the run on a mismatch

cd backend
pip install -r requirements-dev.txt

# 2. Unmodified baseline — must be green before anything else means anything
python -m pytest tests/ -q

# 3. Complete M01-M24 mutation contract
python -m tests.security_mutations --json mutation-matrix.json

```

Both run in CI (`.github/workflows/p0-backend-tests.yml`) once against a
PostgreSQL 16 service container and once against PostgreSQL 17, the engine
hosted Supabase runs. Each matrix is uploaded as a build artifact keyed to the
engine and the exact commit SHA.

M19e and M19f remove the MAINTAIN revoke, a privilege PostgreSQL 16 does not
have. On 16 they are reported `NOT APPLICABLE`: neither scored nor a failure.
The 17 leg must kill them, and `AEOS_EXPECT_PG_MAJOR` makes that leg fail if
its service is not actually 17.

`AEOS_REQUIRE_RLS_TESTS=1` turns a missing database into a hard failure rather
than a silent skip, because a security test that skips quietly is worse than no
test: CI stays green while proving nothing.

## The M01–M24 contract

| ID | Security boundary | Mutation | Primary killing test |
| --- | --- | --- | --- |
| M01 | Every route requires a verified bearer token | authentication dependency replaced by a constant subject | `test_route_authentication.py::test_every_business_route_requires_authentication` |
| M02 | Claims are trusted only after full verification | `jwt.decode(...)` → `jwt.get_unverified_claims(token)` | `test_auth.py::test_forged_signature_is_401` |
| M03 | Actor identity is the DB row selected by verified `sub` | client `user_id` claim overrides the resolved actor | `test_dependencies.py::test_client_supplied_user_id_claim_cannot_replace_the_resolved_actor` |
| M04 | Tenant authority is derived server-side | client `organization_id` claim overrides tenant | `test_dependencies.py::test_client_supplied_organization_id_claim_cannot_grant_another_tenant` |
| M05 | Cross-tenant student SELECT denied | `students_select` → `USING (true)` | `test_rls_enforcement.py::TestCrossTenantSelectDenial::test_foreign_tenant_row_is_invisible[students]` |
| M06 | Cross-tenant assessment SELECT denied | `assessments_select` → `USING (true)` | `TestCrossTenantSelectDenial::test_unfiltered_scan_returns_only_own_tenant[assessments]` |
| M07 | Cross-tenant plan SELECT denied | `intervention_plans_select` → `USING (true)` | `TestCrossTenantSelectDenial::test_foreign_tenant_row_is_invisible[intervention_plans]` |
| M08 | Cross-tenant result SELECT denied | `assessment_results_select` → `USING (true)` | `TestCrossTenantSelectDenial::test_foreign_tenant_row_is_invisible[assessment_results]` |
| M09 | Organization suspension removes access | `tenant.status = 'active'` dropped from `aeos_has_org_access`, `aeos_can_write_org`, `aeos_is_org_admin`; and from application actor resolution | `TestOrganizationLifecycle::test_suspended_organization_cannot_read`; `test_dependencies.py::test_suspended_organization_is_forbidden` |
| M10 | Membership/user deactivation removes access | `membership.status = 'active'` dropped from `aeos_has_org_access`; `status=active` dropped from user lookup | `TestOrganizationLifecycle::test_disabled_member_cannot_read` |
| M11 | DELETE reserved to organization admins | `students_delete` widened admin → teacher | `TestPeerAccessSemantics::test_teacher_may_not_delete_peers_student` |
| M12 | INSERT binds `created_by` to the acting user | `students_insert` drops the actor binding | `TestCrossTenantInsertDenial::test_insert_claiming_foreign_creator_is_rejected` |
| M13 | FK relationships stay inside the tenant | `assessments_insert` FK check collapsed to a tautology | `TestCrossTenantInsertDenial::test_assessment_cannot_reference_foreign_tenant_student` |
| M14 | `organization_id` / `created_by` immutable on UPDATE | identity trigger neutered | `TestPeerAccessSemantics::test_ownership_columns_remain_immutable_on_peer_update` |
| M15 | Business queries carry a server-derived tenant | list and get-by-id drop their tenant filter | `test_students.py::test_cross_tenant_student_object_is_indistinguishable_from_missing` |
| M16 | Service-role credential never reaches an ordinary request | browser falls back to `SUPABASE_SERVICE_ROLE_KEY` when no user token is present; login lookup, or the per-user client, uses the service role; a token naming another database role is forwarded | `test_security_artifacts.py::test_service_role_key_is_not_referenced_by_frontend_source`; `test_database_access.py` |
| M17 | Authentication and authorization deny by default | missing credentials return a default subject; role check always allows | `test_auth.py::test_missing_credentials_are_401`; `test_authorization.py::test_support_role_is_forbidden_from_privileged_writes` |
| M18a | Expired tokens rejected | `verify_exp: False` | `test_auth.py::test_invalid_required_claims_are_401[exp]` |
| M18b | Wrong issuer rejected | `verify_iss: False` | `test_auth.py::test_invalid_required_claims_are_401[iss]` |
| M18c | Wrong audience rejected | `verify_aud: False` | `test_auth.py::test_invalid_required_claims_are_401[aud]` |
| M18d | Invalid signature rejected | `verify_signature: False` | `test_auth.py::test_forged_signature_is_401` |
| M18e | Missing `kid` rejected | fall back to the first published key | `test_auth.py::test_token_without_a_key_id_is_401` |
| M18f | Unknown `kid` rejected | fall back to the first published key | `test_auth.py::test_unknown_key_id_is_401_even_though_a_usable_key_is_published` |
| M18g | Malformed tokens fail closed | JWT error path returns a default subject | `test_auth.py::test_malformed_token_is_401` |
| M18h | Unusable published keys fail closed as 401 | `JWKError` re-raised past the 401 handler (the pre-SEC-G1-06 behaviour) | `test_auth.py::test_published_key_python_jose_cannot_load_is_401_not_a_server_error` (see note on M18h below) |
| M18l | Tokens without `exp` rejected | explicit expiry-presence check removed | `test_auth.py::test_token_with_no_expiry_claim_is_401` |
| M18m | A key the issuer stops publishing stops verifying | cached key set never expires | `test_auth.py::test_revoked_signing_key_is_refused_once_the_cached_key_set_expires`; `test_expired_key_set_is_not_used_when_its_refresh_fails` |
| M19a | Client roles hold no privilege RLS does not govern | 005 stops revoking TRUNCATE on existing tables | `TestPrivilegesRlsDoesNotGovern::test_client_roles_hold_no_rls_blind_privilege`; `test_cross_tenant_truncate_is_refused[*]` |
| M19b | Tables created later do not regain TRUNCATE | 005 stops revoking TRUNCATE from the default privileges | `TestPrivilegesRlsDoesNotGovern::test_tables_created_later_do_not_inherit_rls_blind_privileges` |
| M19c | Tables created later do not regain TRUNCATE (scope) | 005's default-privilege REVOKE issued globally instead of `IN SCHEMA public` | `TestTruncateCascadeAndFutureTables::test_no_default_privilege_entry_grants_rls_blind_privileges`; `test_tables_created_by_every_authorized_creator_withhold_rls_blind_privileges` |
| M19d | `anon` holds no privilege RLS does not govern | 005 revokes from `authenticated` only | `TestTruncateCascadeAndFutureTables::test_truncate_cascade_is_refused_and_every_row_survives[anon-*]`; `test_client_roles_hold_no_rls_blind_privilege[anon]` |
| M20 | WHERE-less writes cannot reach another tenant on any table | `ai_recommendations_delete` → `USING (true)` | `TestWherelessWritesAcrossEveryTable::test_whereless_delete_leaves_org_a_untouched[*-ai_recommendations]` |
| M18n | A failed key-set refresh fails closed | the expired set is returned when its refresh fails | `test_auth.py::test_expired_key_set_is_not_used_when_its_refresh_fails` |
| M18o | An unknown `kid` forces at most one key-set fetch per interval | the forced-refresh bound is removed | `test_auth.py::test_unknown_key_ids_force_at_most_one_refresh_per_interval`; `test_rotated_in_key_verifies_once_a_spent_refresh_interval_passes` |
| M19e | Client roles hold no MAINTAIN (PostgreSQL 17) | 008 stops revoking MAINTAIN on existing tables | `TestMaintainPrivilege::test_client_roles_cannot_reindex_any_table[*]`; `test_client_roles_hold_no_rls_blind_privilege[*]` |
| M19f | Tables created later do not regain MAINTAIN | 008 stops revoking MAINTAIN from the default privileges | `test_tables_created_later_do_not_inherit_rls_blind_privileges`; `test_no_default_privilege_entry_grants_rls_blind_privileges` |
| M22a | `anon` cannot execute the SECURITY DEFINER helpers | 008 stops revoking EXECUTE from `anon` | `TestHelperFunctionExecution::test_anon_cannot_call_any_security_definer_helper` |
| M22b | Helpers created later are not executable by `anon` | 008 stops revoking EXECUTE from `anon` in the default privileges | `TestHelperFunctionExecution::test_helpers_created_later_are_not_executable_by_anon`; `test_no_default_privilege_entry_grants_anon_execute` |

### M21 — AI feedback drafts belong to the requesting teacher

Added with migration 007 ([repair record](DRAFT_OWNERSHIP_REPAIR_2026_10_17.md)). Inside one organization, only the requesting teacher and org admins read a draft, and only the requesting teacher decides it.

| ID | Security boundary | Mutation | Primary killing test |
| --- | --- | --- | --- |
| M21a | Service reads limited to requester or admin | `_can_read` → `return True` | `test_ai_feedback.py::test_peer_teacher_cannot_read_list_or_decide_another_teachers_draft` |
| M21b | Service decisions limited to the requester | `not_draft_owner` check removed | `test_ai_feedback.py::test_admin_can_read_but_not_decide_another_teachers_draft` |
| M21c | Ownership read helper | requester check → `aeos_has_org_access` | `test_ai_feedback_rls.py::test_only_the_requester_and_org_admins_read_a_feedback_chain[*]` |
| M21d | Peer cannot read another teacher's student response | `ai_feedback_requests_select` → 006 org-wide policy | `test_only_the_requester_and_org_admins_read_a_feedback_chain[ai_feedback_requests]` |
| M21e | Peer cannot read another teacher's draft | `ai_feedback_drafts_select` → 006 org-wide policy | `test_only_the_requester_and_org_admins_read_a_feedback_chain[ai_feedback_drafts]` |
| M21f | Peer cannot read another teacher's decisions | `ai_feedback_decisions_select` → 006 org-wide policy | `test_only_the_requester_and_org_admins_read_a_feedback_chain[ai_feedback_decisions]` |
| M21g | Database refuses a decision by anyone but the requester | trigger's `decided_by = created_by` check removed | `test_ai_feedback_rls.py::test_only_the_requesting_teacher_can_decide_a_draft` |

### M23 — Intervention plan audit trail

Added with migration 010 ([audit logging record](INTERVENTION_PLAN_AUDIT.md)). Every plan create and update is audited in the same transaction, audit rows cannot be rewritten, and a plan from AI feedback needs the latest decision to be an approval.

| ID | Security boundary | Mutation | Primary killing test |
| --- | --- | --- | --- |
| M23a | Every plan create leaves an audit row | `intervention_plans_audit_insert` trigger removed | `test_intervention_plan_audit_db.py::test_api_plan_create_writes_one_create_audit_row_with_identifiers_only` |
| M23b | Every plan change is attributed to who made it | `intervention_plans_audit_update` trigger removed | `test_data_api_insert_and_update_are_audited_with_the_signed_in_actor` |
| M23c | Audit rows cannot be rewritten by any role | `audit_logs_append_only` trigger removed | `test_no_role_can_rewrite_an_audit_row[*]` |
| M23d | An approval later rejected cannot become a plan | "later decision exists" check removed from the plan function | `test_an_earlier_approval_cannot_be_used_after_a_later_rejection` |
| M23e | A rejected decision cannot become a plan | decision-kind and approved-text checks removed from the plan function | `test_database_refuses_unapproved_or_foreign_requests[*-not_approved]` |
| M23f | One approval yields at most one plan | `audit_logs_one_plan_per_ai_feedback_decision` unique index removed | `test_one_provenance_row_per_decision_is_enforced_by_a_unique_index` |

### M24 — Assessment and assessment result audit trail

Added with migration 011 ([audit logging record](INTERVENTION_PLAN_AUDIT.md)). The killing tests are in `test_assessment_audit_db.py`.

| ID | Security boundary | Mutation | Primary killing test |
| --- | --- | --- | --- |
| M24a | Every assessment create leaves an audit row | `assessments_audit_insert` trigger removed | `test_api_assessment_create_writes_one_audit_row` |
| M24b | Every assessment change leaves an audit row | `assessments_audit_update` trigger removed | `test_data_api_writes_are_audited_with_the_signed_in_actor[assessments]` |
| M24c | Every result create leaves an audit row | `assessment_results_audit_insert` trigger removed | `test_api_result_create_writes_one_audit_row` |
| M24d | Every result change leaves an audit row | `assessment_results_audit_update` trigger removed | `test_data_api_writes_are_audited_with_the_signed_in_actor[assessment_results]` |
| M24e | A change is attributed to who made it | signed-in actor replaced by the record's author | `test_data_api_writes_are_audited_with_the_signed_in_actor[*]` |
| M24f | Audit rows never hold student text or scores | metadata starts from the whole record | `test_free_text_and_scores_are_named_but_never_copied[*]` |

### On M18e and M18f

The weakening these guard against is not "no key found" — that already fails
closed — but "guess the key anyway". Both mutants therefore fall back to the
first published JWKS key, and both new tests sign with the **real** key so that
a guessing implementation would genuinely accept the token.
`test_unknown_signing_key_is_401` alone could not detect this: it publishes a
JWKS with no usable key, so a guessing implementation still fails.

### M18i–M18k — the published key pins the algorithm

Supabase signs sessions with ES256 (ECC P-256, the algorithm it recommends) or
RS256, and a JWKS can hold both during a rotation. `signing_algorithm()` maps
each published key to exactly one algorithm: RSA → RS256, EC P-256 → ES256.
Every other key is refused with 401, and a symmetric key is always refused.
The key is then built for that one algorithm before any signature is checked.

| ID | Security boundary | Mutation | Primary killing test |
| --- | --- | --- | --- |
| M18i | A published symmetric key never verifies a token | `oct` keys mapped to HS256 | `test_auth.py::test_symmetric_key_in_the_jwks_is_never_accepted` |
| M18j | The token header cannot choose the algorithm | key built for, and decode allowed, the header's `alg` | `test_auth.py::test_algorithm_the_published_key_does_not_allow_is_401[rs512-signed-by-the-published-rsa-key]` |
| M18k | The key that verifies is exactly the entry that was checked | raw JWKS entry handed to python-jose | `test_auth.py::test_published_key_this_backend_must_not_use_is_401_even_if_jose_accepts[ec-p256-entry-wrapping-nested-keys]` |

All three killing tests use a token that verifies against a key the JWKS
really contains, so a weakened implementation would genuinely accept it. The
M18i token is correctly HMAC-signed with the published secret. The M18j token
is signed by the real RSA private key, but with RS512 rather than the RS256 the
key is published for. The M18k token is signed by a P-384 key nested inside a
P-256 entry: python-jose treats any dict with a `keys` member as a key set.

## No mutant is excluded from the score

Every mutant in the contract is scored. There is no EQUIVALENT category in use
and no mutant is excluded from the denominator.

This is a correction. An earlier revision excluded exactly one mutant —
removing `AND tenant.status = 'active'` from `aeos_can_write_org` — as proved
equivalent, and shipped a 29/29 score on that basis. **Independent verification
refuted the proof.** The mutant is live and non-equivalent.

The proof's reasoning was that "UPDATE and DELETE must first locate the row,
which applies the SELECT policy governed by `aeos_has_org_access`". That holds
only for statements carrying a `WHERE` or `RETURNING` clause. PostgreSQL applies
a table's SELECT policy to an UPDATE only when the statement must locate rows,
so a bare `UPDATE students SET ...` never consults it and `students_update`'s
`USING` clause — `aeos_can_write_org` alone — is the only remaining control.
`students_update`'s `WITH CHECK` adds nothing for a row with `school_id IS NULL`,
because that conjunct is then satisfied vacuously.

All 20 probes in the withdrawn proof used `WHERE`, so all 20 were masked by the
SELECT policy and the mutation looked inert. Against a suspended tenant the
mutant in fact returns `UPDATE 1` and persists the unauthorized value.

`tests/equivalence_proof_can_write_org.py` has been deleted along with its CI
step: its premise is refuted and there is no equivalence claim left to re-prove.

The mutant is now killed behaviourally by
`tests/test_rls_enforcement.py::TestOrganizationLifecycle::test_suspended_organization_cannot_update_without_a_where_clause`,
which issues an UPDATE with no `WHERE` and no `RETURNING` against a student row
with `school_id IS NULL` in a suspended organization, and asserts both that the
statement affects zero rows and that the stored value is unchanged.

## Negative controls

Two independent mechanisms show the suite can observe a breach rather than
merely passing:

- `test_rls_enforcement.py::TestNegativeControl` disables the specific RLS
  protection under test and asserts the same attack then succeeds — covering
  SELECT, unfiltered scan, UPDATE, DELETE, INSERT and suspension denial, and
  it re-grants TRUNCATE to show the cross-tenant wipe that 005 prevents, and
  switches RLS off per table to show the WHERE-less sweep sees every write. If
  those ever stop observing a breach, the module has become vacuous.
- The mutation contract above, which breaks each control at source and records
  the assertion that fires.

## Scope and limits

- **Synthetic data only.** Every row is generated in the test files. No real
  student information is used at any point.
- **Disposable databases only.** Each run creates and drops its own scratch
  database. The production database is never used.
- **RLS measures the direct-database / PostgREST boundary.** Business routes
  query as the signed-in user, so RLS constrains them as well, in addition to
  explicit application-layer tenant scoping (M15). The exceptions are the four
  service-role writes listed in `backend/app/services/supabase_service.py`,
  which carry `BYPASSRLS`.
- **The frontend M16 case is verified at source level.** The harness performs a textual
  substitution in the frontend and does not run a frontend build, so it proves
  the guard against service-role exposure is live, not that the mutated
  frontend would compile.
- This verification measures whether the security suite can fail. It is not a
  penetration test, not a formal proof, and not a compliance certification.

### On M18l, M18m, M19c and M19d

- **M18l.** python-jose (3.3.0 through 3.5.0) returns early from `_validate_exp`
  when `exp` is absent, so `verify_exp: True` accepts a token that never
  expires. `get_current_user` now requires the claim explicitly. python-jose's
  `require_exp` option was not used: it also forces `verify_exp` on, which would
  make M18a (`verify_exp: False`) undetectable.
- **M18m.** Before this change the key set was cached for the life of the
  process, and a cached `kid` that still matched never caused a refresh, so a
  revoked key kept verifying. The cache now expires after
  `JWKS_MAX_AGE_SECONDS` (600 s), and a due refresh that fails returns 503
  rather than reusing the expired set.
- **M19c.** A global `ALTER DEFAULT PRIVILEGES ... REVOKE` does not take back a
  per-schema default GRANT, so this mutant applies cleanly and leaves new tables
  in `public` with TRUNCATE. It is the realistic way to get 005 wrong.
- **M19d.** Shows the `anon` half of the TRUNCATE denial is tested on its own,
  not only implied by the `authenticated` cases.

### On M18h after composing the key-type policy

PR #20 introduced M18h with `test_unusable_published_key_is_401_not_a_server_error[*]`
as its killer: against an RS256-only verifier, an EC or a symmetric key under
the token's `kid` made python-jose raise `JWKError`. PR #22 pins each key type
to one algorithm, so in the composed tree an EC P-256 key is used for ES256 and
a symmetric key is refused before python-jose sees it. Neither case reaches
`JWKError` any more, so that test still asserts 401 but no longer kills M18h.
M18h is killed, and only killed, by the one remaining `JWKError` path: an EC
P-256 key published without its coordinates. This was checked by applying M18h
to the composed tree and recording the failing test, not inferred.

### On M20

M20 exists to prove the WHERE-less sweep closes a real gap. With
`ai_recommendations_delete` widened to `USING (true)`, every test that existed
before the sweep still passes, because none issues a DELETE against
`ai_recommendations`, and a DELETE carrying a `WHERE` clause would be masked by
the SELECT policy anyway. Only
`TestWherelessWritesAcrossEveryTable` fails, in all four attacker scenarios.
