# B01 — Repository truth

**Status: PARTIAL.** This is a source inventory, not a fresh-Codespaces
verification. No application, schema, or security behavior was changed.

## Repository identity

| Item | Evidence |
|---|---|
| Canonical repository | `marshallchristopher473-netizen/AEOS` |
| Canonical `main` at audit time | `7876dcff644d27ddc4fe9545f1a1c13f07a95233` (GitHub branch listing and commit API) |
| Local branch | `copilot/aeos-august-execution-mode` |
| Local `HEAD` | `394d5cfa7c232cfe05699caf1a0984d5e52d2cb1` (`Initial plan`) |
| Local base | `7876dcf` (`Merge pull request #79: M4 intervention plan audit logging`) |
| Working tree | Clean at inspection |
| Current PR | #82, draft, against `main` |

The requested commands ran in the provided repository checkout, which is on a
PR branch, not in a fresh Codespace checked out on `main`. The local branch
contains only its `Initial plan` commit above the shallow-clone base; this
does not establish that the environment is the requested fresh `main`
Codespace.

## Architecture map

| Area | Observed paths and role |
|---|---|
| Backend | `backend/app/main.py`; FastAPI routes in `backend/app/api/` for health, students, assessments, assessment results, intervention plans, and AI feedback. |
| Authentication and authorization | `backend/app/core/auth.py` verifies Supabase JWTs using configured JWKS, issuer, audience, signature, and expiry. `backend/app/core/dependencies.py` maps the verified subject to an active database user and organization and derives role/tenant context server-side. |
| Tenant-scoped data access | `backend/app/services/tenant_scope.py` applies server-derived organization filters; `backend/app/services/supabase_service.py` runs business routes as the signed-in user under RLS and lists the four writes that use the service role. |
| Database | Ten ordered SQL migrations, `backend/supabase/migrations/001_initial_schema.sql` through `010_intervention_plan_audit.sql`; tenant RLS policies and related hardening are present in migrations 002–008. |
| Frontend | Next.js app in `frontend/src/app/`, shared API/auth helpers in `frontend/src/lib/`, and six JavaScript/Python test files in `frontend/tests/`. |
| Backend tests | `backend/tests/` contains 24 `test_*.py` modules, including auth, authorization, route authentication, RLS enforcement, assessments, student, result, intervention, and AI-feedback coverage. |
| CI | `.github/workflows/p0-backend-tests.yml` defines backend, frontend, and PostgreSQL 16/17 RLS/mutation jobs. Despite its filename, the current workflow is not backend-only. |
| ELA pilot/evaluation | (Removed after this inventory: it had no authentication. See git history.) `ela-pilot/` was a separate Next.js/SQLite application with its own tests. No Grade 6–8 ELA evaluation/experiment harness path was found in the repository inventory. Its relationship to the active authenticated AEOS workflow is not established here. |
| Environment documentation | `backend/.env.example`, `frontend/.env.example`, and the local-development and sign-in sections of `README.md`. Backend secrets are documented as server-side; the frontend example identifies only public Supabase settings. |

## Launch-critical status

Statuses below describe evidence available at this audit, not a security
certification. Source presence or an earlier CI success does not prove a
current-main or independent-review gate.

| Subsystem | Status | Evidence / remaining limit |
|---|---|---|
| Repository truth / fresh Codespace identity | **PARTIAL** | Canonical `main` and its SHA were confirmed through GitHub; shell commands ran on a clean PR checkout, not a fresh Codespace on `main`. |
| Backend environment and import path | **PARTIAL** | Pinned dependency files and import checks exist; no install/import command was run in this B01 block. |
| JWT validation | **PARTIAL** | Code explicitly checks signature, issuer, audience, expiry, subject, and JWKS key selection; this block did not run auth tests or verify a live Supabase issuer/JWKS configuration. |
| Server-derived user, organization, role, and actor | **PARTIAL** | Dependencies derive identity from the verified JWT subject and active database rows; execution/adversarial evidence for this exact `main` tree was not established in B01. |
| Student, Assessment, AssessmentResult, Intervention tenant isolation | **PARTIAL** | Shared tenant filters and route tests exist; database enforcement is defined in migrations. No fresh cross-tenant run was performed in this block. |
| Direct PostgreSQL RLS | **PARTIAL** | RLS migrations and required PostgreSQL 16/17 CI jobs exist; current `main` has no workflow run in the queried Actions results. |
| Assessment/teacher-review workflow | **PARTIAL** | Assessment, result, and intervention endpoints and a teacher review UI are present. This block did not execute an end-to-end authenticated workflow. |
| AI-assisted grading and teacher authority | **PARTIAL** | AI feedback is a separate draft/decision path and is disabled by default in `backend/.env.example`; a Grade 6–8 evaluation harness and its controlled grading loop are not established. |
| Grade 6–8 ELA evaluation harness | **MISSING** | No matching evaluation/experiment path was found in the bounded repository inventory. |
| Frontend install, lint, type-check, tests, and build | **PARTIAL** | Package scripts, lockfile, and workflow steps exist; no local commands were run in this B01 block. |
| CI quality gate | **PARTIAL** | Workflow defines backend, frontend, and PostgreSQL/RLS checks. The current PR run is `action_required` with zero jobs; no run was returned for branch `main`. |
| Branch protection | **BLOCKED** | GitHub branch listing reports `main` as `protected: false`. |
| P0 security completion / independent review | **BLOCKED** | No current-main independent-review PASS was established. `docs/P0_VERIFICATION_RECORD.md` identifies its evidence as `main @ b9c68aa`, not the current `7876dcf` main. Issue #1 therefore remains blocked pending its stated P0 gate. |
| Deployment, rollback, and pilot readiness | **NOT TESTED** | No deployment or rollback was performed or verified in B01. |

## Commands run and results

The five requested inventory commands were run from the repository root:

```bash
git status --short --branch
git rev-parse HEAD
git branch -a
git log --oneline --decorate -15
find . -maxdepth 3 -type f | sort | sed -n '1,240p'
```

Their checkout-identifying output was:

```text
## copilot/aeos-august-execution-mode...origin/copilot/aeos-august-execution-mode
394d5cfa7c232cfe05699caf1a0984d5e52d2cb1
* copilot/aeos-august-execution-mode
  remotes/origin/copilot/aeos-august-execution-mode
394d5cf (HEAD -> copilot/aeos-august-execution-mode, origin/copilot/aeos-august-execution-mode) Initial plan
7876dcf (grafted) Merge pull request #79: M4 intervention plan audit logging
```

The `find` command listed the checkout's files, including `.github/workflows/`,
the backend and frontend trees, the ten backend migrations, the test modules,
`ela-pilot/`, and the documentation paths summarized above. Its output was
limited to the first 240 sorted paths as specified by the command.

Additional read-only evidence collected:

```bash
find backend/app/api -maxdepth 1 -type f -name '*.py'
find backend/tests -maxdepth 1 -type f -name 'test_*.py' | wc -l
find backend/supabase/migrations -maxdepth 1 -type f -name '*.sql'
find . -maxdepth 3 -iname '*evaluation*' -o -iname '*experiment*'
git show --stat --oneline HEAD
git diff --stat 7876dcff644d27ddc4fe9545f1a1c13f07a95233..HEAD
```

The route command returned six Python route files; the test count was `24`;
the migration command returned 001–010; the evaluation/experiment search
returned no paths; and the branch diff was empty.

## Test/build and CI evidence

- **This B01 block:** no backend, frontend, database, build, or security tests
  were run. Do not interpret that as PASS.
- **PR #82 workflow evidence:** the latest run available while preparing this
  report was `50784940256` for the preceding head
  `ff37cdc649afcac9e39c3d242e6843f2bb42c1fa`; it concluded `action_required`
  and GitHub returned zero jobs. No run was available for the final report
  commit, so this supplies no test result for that commit.
- **Current `main`:** the queried `P0 Security Candidate` workflow returned
  zero runs filtered to branch `main`.
- **Earlier PR #79 head:** Actions run
  [50702323538](https://github.com/marshallchristopher473-netizen/AEOS/actions/runs/50702323538)
  at `d89f19280f47360c1d3a85d37d2ce42cadbf57a4` concluded `success`, with
  successful `backend-tests`, `frontend-validation`, `rls-enforcement (16)`,
  and `rls-enforcement (17)` jobs. The job summary records successful backend
  suite/import steps, required RLS and mutation steps, and frontend install,
  tests, lint, type-check, build, browser fixture, and dependency audit steps.
  This is evidence for that PR head only; it is not represented as a fresh run
  against the current `main` SHA.
- `docs/P0_VERIFICATION_RECORD.md` is explicitly historical evidence for
  `b9c68aa`; it is not substituted for current-main validation.

## Current blockers and B02 recommendation

1. **B01 remains PARTIAL:** run the five requested commands in a fresh
   Codespace based on `main`, verify the clean worktree and expected SHA, and
   record that Codespace's identity. This environment is a PR branch checkout,
   not that Codespace.
2. **P0 remains BLOCKED:** obtain current-head security/RLS and independent
   review evidence before treating issue #1's gate as satisfied. Do not start
   feature work while a stop condition remains.
3. **B02 next, after B01 identity is confirmed:** verify only the pinned backend
   dependency installation and backend import/startup path in the smallest
   practical Codespace. Capture exact command output; make no fixes or scope
   expansion in that block.

**Block record:** status `PARTIAL`; no Codespace was launched by this session,
so Codespace stop state and core-hours used are not measured here.
