# Two-tenant attack test (real tokens)

Checks that a signed-in user in one organization cannot read or change another
organization's data, over HTTP, with tokens issued by a real Supabase Auth server.
Latest results: [REPORT-2026-12-29.md](REPORT-2026-12-29.md).

There are two versions. **Only a hosted run counts toward SEC-G1-01**, and it has not been
run yet.

## Local run

```bash
pip install -r backend/requirements.txt
evidence/two-tenant/run.sh        # PYTHON=/path/to/python to choose an interpreter
```

It needs Docker and free ports 8000 and 8001, and takes under a minute once the images
are downloaded. It exits non-zero if any check fails or any weakened rule goes unnoticed.
Keys are generated per run in a temporary folder and removed afterwards. Every address is
hard-coded to `127.0.0.1`, because the test empties the AEOS tables it runs against.

## Hosted run (staging only)

`hosted_attack.py` runs a smaller version of the attack against staging, through its real
gateway and optionally the deployed backend. It needs Python 3.9 or later and nothing else.

```bash
python3 evidence/two-tenant/hosted_attack.py \
  --supabase-url https://<staging project>.supabase.co \
  --anon-key <publishable key> \
  --backend-url https://<aeos-api production domain>
```

It asks for the passwords of `pilot.teacher`, `pilot.admin` and `orgb.teacher` without
showing them, and never prints or saves passwords or tokens. It accepts only `example.com`
accounts. Updates and deletes ask the database to roll back if they would have succeeded.
An insert that succeeds would leave a row named `PROBE` and is reported as a failure.
Do not commit the project URL.

The other organization's `audit_logs` rows are attacked only in the direction where a
signed-in admin can see them; the script lists what it could not test.

| File | Purpose |
| --- | --- |
| `run.sh` | Starts the stack, applies `backend/supabase/migrations/`, runs the backend and the attack, removes the stack |
| `attack.py` | The local attacks, positive controls and negative controls |
| `schema_fingerprint.sql` | Read-only hashes of policies, grants, functions, triggers and constraints, to compare with a hosted project |
| `hosted_attack.py` | The attack for a hosted staging project |
| `seed_staging_org_b.sql` | The second organization's account link and synthetic rows on staging |
| `genkeys.py`, `nginx.conf` | Throwaway ES256 key; gateway routing |

It is not part of CI.
