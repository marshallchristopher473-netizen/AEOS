# M5 — Staging deploy runbook

Status: **steps 1–3 done (database, backend, frontend); the synthetic teacher can
sign in. AI feedback (step 4) and most of the end-to-end check (step 5) are not
done yet.** Nothing in this file has been done on a hosted service
until the record at the bottom says so.

## Definition of done

One synthetic teacher signs in on the staging site, creates an intervention
plan from teacher-approved AI feedback, and a synthetic admin sees that
plan's audit history. Synthetic data only.

## Architecture

```
Browser ──► aeos (Vercel, Next.js, root: frontend/)
              │  /api/* rewrite (server side, same origin for the browser)
              ▼
            aeos-api (Vercel Python function, FastAPI, root: backend/)
              │  each user's own token; service-role key for
              │  four listed writes, server side only
              ▼
            Supabase staging project (migrations, synthetic seed)
```

The browser only ever holds the Supabase URL and the anon (publishable) key.
The service-role key and the AI provider key live only on `aeos-api`.

## Hosting choice

| Option | Cost now | Fit | Verdict |
| --- | --- | --- | --- |
| Second Vercel project for `backend/` | $0 (Hobby) | Same team and tooling as the frontend; FastAPI is detected from `requirements.txt` and `app/main.py` with no code change | **Chosen** |
| Render free web service | $0 | New account, cold starts of up to a minute | Fallback |
| Replit deployment | Paid | Adds a recurring cost before validation | Not now |

Watch before a **paid** pilot: Vercel's Hobby plan terms limit it to
non-commercial use, and the Supabase free tier pauses inactive projects.
Both are fine for synthetic staging; revisit when money or real data arrive.

## Repository config (this PR)

| File | Purpose |
| --- | --- |
| `backend/vercel.json` | Up to 60 s per request; keeps tests, migrations, caches and `.env` files out of the function bundle |
| `backend/.python-version` | Python 3.12 (full backend suite verified on 3.12) |
| `backend/supabase/staging/seed_synthetic_pilot.sql` | One synthetic pilot org, school, teacher and admin; idempotent; refuses to run until both sign-in accounts exist |

## Steps

Each step has an owner. "You" means a dashboard action only you can take.

### 1. Staging database — Supabase

1. **You:** create a new free project named `aeos-staging` (the existing
   `AEOS-MVP` project holds an older, incompatible schema).
2. **Claude:** apply every migration in `backend/supabase/migrations/` in order.
   Migration 001 also inserts a sample "Demo District" org and user. No one
   can sign in as that user, because it has no matching auth account.
3. **You:** Authentication → Users → Add user, with "Auto Confirm User"
   checked, for:
   - `pilot.teacher@aeos-staging.example.com`
   - `pilot.admin@aeos-staging.example.com`

   Use strong, unique passwords and keep them in your password manager.
4. **Claude:** run `seed_synthetic_pilot.sql`. Done when its final query
   returns 2 rows (one teacher, one admin).

### 2. Backend — new Vercel project `aeos-api`

1. **You:** Vercel → Add New → Project → import this repository and set
   **Root Directory** to `backend`.
2. **You:** set these environment variables (Production). Mark the secret
   ones **Sensitive**.

| Variable | Value | Secret |
| --- | --- | --- |
| `APP_ENV` | `staging` | no |
| `DEBUG` | `false` | no |
| `SUPABASE_URL` | staging project URL | no |
| `SUPABASE_ANON_KEY` | staging **legacy** anon key (starts with `eyJ`) | no |
| `SUPABASE_SERVICE_ROLE_KEY` | staging **legacy** service-role key (starts with `eyJ`) | **yes** |
| `CORS_ALLOWED_ORIGINS` | the frontend's production URL, e.g. `https://aeos-….vercel.app` | no |
| `AEOS_AI_FEEDBACK_ENABLED` | `false` until step 4 | no |

   Use the keys on Supabase's **Legacy** tab. The pinned `supabase==2.5.0`
   client rejects the newer `sb_secret_…` and `sb_publishable_…` keys with
   "Invalid API key".

3. **You:** deploy. Done when `https://<aeos-api URL>/health` returns 200.

Variables apply only to builds made after they are saved, so **redeploy** after
any change. `/health` uses only the anon key. Signed-in requests send the anon
key with the user's own token, so both keys must be set: the service-role key is
first exercised by opening one student (its audit row).

### 3. Frontend — existing Vercel project `aeos`

| Variable | Value | Secret |
| --- | --- | --- |
| `NEXT_PUBLIC_SUPABASE_URL` | staging project URL | no (public) |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | staging anon / publishable key | no (public) |
| `AEOS_API_URL` | the `aeos-api` **production** URL | no |

Leave `NEXT_PUBLIC_API_URL` unset, so browser calls stay same-origin through
the `/api` rewrite. **Never** add the service-role key here.

Add the `NEXT_PUBLIC_*` variables as **Config**: Vercel refuses that prefix on a
**Secret** variable.

The rewrite is computed at build time, so **redeploy** after setting
`AEOS_API_URL`. Point it at the backend's production URL, not a preview URL:
preview deployments are behind Vercel Authentication and would reject the
proxy.

### 4. AI feedback (needed for "plan from approved AI feedback")

This calls a paid, usage-based provider API. Synthetic test volume costs
cents, and the per-user and per-org daily cost caps below bound it.

| Variable (on `aeos-api` only) | Staging value |
| --- | --- |
| `AEOS_AI_FEEDBACK_ENABLED` | `true` |
| `AEOS_AI_FEEDBACK_API_KEY` | provider key (**Sensitive**) |
| `AEOS_AI_FEEDBACK_MODEL` | a model ID your provider account lists |
| `AEOS_AI_FEEDBACK_INPUT_USD_PER_MTOK` / `_OUTPUT_USD_PER_MTOK` | current prices for that model |
| `AEOS_AI_FEEDBACK_ORG_ALLOWLIST` | `5e0d0000-0000-4000-8000-000000000001` (the synthetic org only) |
| `AEOS_AI_FEEDBACK_APPROVED_RUBRICS` | `RUB-CER3@0.1:<sha256>`, only after a teacher has reviewed that rubric (gate in `AI_FEEDBACK_DRAFTING.md`; the server refuses every request until it is set) |
| `AEOS_AI_FEEDBACK_TIMEOUT_SECONDS` | `25` |
| `AEOS_AI_FEEDBACK_MAX_RETRIES` | `1` (keeps a worst-case request under the 60 s limit) |
| `AEOS_AI_FEEDBACK_USER_DAILY_COST_MICROUSD` | `500000` ($0.50) |
| `AEOS_AI_FEEDBACK_ORG_DAILY_COST_MICROUSD` | `2000000` ($2.00) |

Redeploy `aeos-api` after changing them.

### 5. End-to-end check (synthetic)

| # | Action | Pass when |
| --- | --- | --- |
| 1 | Teacher signs in on the staging site | Lands on the home page, no errors |
| 2 | Teacher adds a synthetic student and an assessment | Both appear in their lists |
| 3 | Teacher drafts AI feedback, approves it, creates a plan | Plan page opens |
| 4 | Teacher tries to create a second plan from the same decision | Refused (409) |
| 5 | Teacher opens the plan | No audit history section shown (403 hidden) |
| 6 | Admin signs in and opens the same plan | Audit history lists `intervention_plan.create` and `intervention_plan.created_from_ai_feedback` |
| 7 | Sign out | Returns to the login page; `/api` calls now fail with 401 |

## Security checklist

- [ ] Service-role key exists only on `aeos-api`, marked Sensitive
- [ ] Frontend env holds only the URL, the anon key and `AEOS_API_URL`
- [ ] `CORS_ALLOWED_ORIGINS` is one explicit origin (wildcard is rejected at startup)
- [ ] AI feedback is allowlisted to the synthetic org only
- [ ] No real student or staff data anywhere in staging

## Gates still open before real student data

- Reads of plans, assessments and results are not audited (see `INTERVENTION_PLAN_AUDIT.md`).
- Live cross-tenant testing on a hosted project (P0, issue #1) is not done.
- A signed data-use agreement (FERPA) with the pilot school or district.
- Hosting and database plans that allow commercial use, with a DPA.

## Deploy record

| Date | Step | Result | By |
| --- | --- | --- | --- |
| 2026-12-22 | 1.1 Create `aeos-staging` | Done: free plan, us-east-1, PostgreSQL 17.12, empty before migrating | Claude |
| 2026-12-23 | 1.2 Migrations `001`–`010` | Done: all ten applied in order | Claude |
| 2026-12-23 | Schema matches the repository | Pass: see below | Claude |
| 2026-12-23 | Ownership gate (`public_ownership_guard.sql`) | Pass: no public object owned by a role other than `postgres` | Claude |
| 2026-12-23 | Supabase security advisors | 0 errors, 12 warnings, triaged below | Claude |
| 2026-12-23 | 1.3 Sign-in accounts | Done: teacher and admin exist, both confirmed | You |
| 2026-12-23 | 1.4 Seed | Done: 2 rows, one teacher and one admin, each linked to its sign-in account | Claude |
| 2026-12-23 | Tenant isolation, both accounts | Pass (database level): see below | Claude |
| 2026-12-23 | 2 Backend `aeos-api`, commit `17b34d9` | Done: `/health` returns 200 with the database connected | You (deploy), Claude (check) |
| 2026-12-23 | 2 Unauthenticated access | Pass: all 5 data routes return 401 with no token, a junk token, the anon key, and a forged token naming the teacher | Claude |
| 2026-12-23 | 2 `CORS_ALLOWED_ORIGINS` | Not set, so only the default `http://localhost:3000` is allowed; a preflight from another origin returns 400. The site works because its calls go through the same-origin `/api` rewrite | Claude |
| 2026-12-23 | 3 Frontend `aeos`, commit `17b34d9` | Done: the live bundle holds the staging URL and anon key, and `/api/health` reaches the backend | You (deploy), Claude (check) |
| 2026-12-23 | 5.1 Teacher signs in | Pass: first real sign-in, then an empty Students list; see below | You |
| 2026-12-23 | 5.2 Teacher adds a student and an assessment | Pass: both rows are in the pilot organization, created by the teacher. The student has its `student.create` audit row | You (add), Claude (check) |
| 2026-12-23 | Assessment audit | **Gap found:** the assessment had no audit row. Fixed by migration `011`. That first test assessment stays without one | Claude |
| 2026-12-23 | Migration `011`, from commit `c534b2b` | Done: function body hash equals the merged file, all 4 triggers enabled, `anon` and `authenticated` cannot execute the function | Claude |
| 2026-12-24 | Assessment audit, live site | Pass: one new assessment produced exactly one `assessment.create` row at the same timestamp, naming the teacher and the pilot organization, with only `student_id` and `status` in the metadata. Updates and results: NOT RUN on staging | You (add), Claude (check) |
| 2026-12-27 | Before migration `012` | `assessment_results` held 0 rows, so no row could break the new constraints | Claude |
| 2026-12-27 | Migration `012`, from commit `5b77aea` | Done: recorded SQL is identical to the file (MD5 `615f6df4264b77980fea6db6a7d3ed37`), all 4 result constraints present, 11 delete-audit and 2 student-audit triggers enabled, `anon` and `authenticated` cannot execute the 2 new functions | Claude |
| 2026-12-27 | Backend after `012` | `/health` returns 200; `/students` without sign-in returns 401 | Claude |
| — | `012` behaviour on staging (rejecting bad values, writing delete and student audit rows) | NOT RUN. Tested only on local PostgreSQL | — |
| — | 4 AI feedback; 5.3–5.7 | NOT RUN | — |

The project reference is left out on purpose: the README forbids committing the
Supabase URL.

### How the schema was compared

The migrations were sent with full-line comments removed (outside function
bodies) and no other change. A read-only catalog query then hashed the columns,
constraints, indexes, policies, triggers, function definitions, enums, row-level
security flags, and table and function privileges. All 10 hashes on staging
equal those of a local database built from the original files. `MAINTAIN`, which
exists only on PostgreSQL 17, was checked separately: `anon` and `authenticated`
hold it on no table.

This shows the hosted schema is the reviewed one. It does not replace the
end-to-end check in step 5.

### Tenant isolation check

Each account was simulated in a read-only transaction (`authenticated` role with
that user's ID). The sample "Demo District" from migration 001, with 1 user and
2 made-up students, served as the other tenant.

| Can see | Teacher | Admin |
| --- | --- | --- |
| Organizations | Own only | Own only |
| Users | Self only | Teacher and admin of own org |
| Demo District students | 0 of 2 | 0 of 2 |
| Has admin rights | No | Yes, own org only |

This covers reads at the database. It is not a real sign-in: nobody has signed
in with these passwords through the app yet (step 5).

### First real sign-in

The teacher signed in from a phone browser at 19:24 UTC. The staging logs show
the whole chain succeeding: password sign-in, token signing keys fetched by the
backend, the active user looked up by sign-in ID, the organization confirmed
active, then students read with the filter set to the teacher's own organization.

The user lookup returned a row, which row-level security denies to the anon key,
so this also shows that the service-role key works.

Not covered: admin sign-in, any write, and a cross-tenant attempt through the
deployed app.

### Security advisor warnings

| Warning | Count | Assessment |
| --- | --- | --- |
| Signed-in users can execute a `SECURITY DEFINER` function: access helpers (`aeos_has_org_access` and similar) | 6 | Intended. The row-level security policies call them, and each answers only about the caller, from `auth.uid()` |
| Same warning: trigger functions | 5 | Low risk. PostgreSQL refuses to run a trigger function outside a trigger. Revoking the unused grant would be a tidy follow-up |
| Leaked password protection is off (new when re-checked after `011`; not caused by it) | 1 | Acceptable for synthetic accounts. Turn it on before real users sign in |
| `set_updated_at` has no fixed `search_path` | 1 | Low risk. It is not `SECURITY DEFINER` and only sets a timestamp. Follow-up migration |
