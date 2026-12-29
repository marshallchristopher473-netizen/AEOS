# Two-tenant attack test (real tokens, local Supabase stack)

Checks that a signed-in user in one organization cannot read or change another
organization's data, over HTTP, with tokens issued by a real Supabase Auth server.
Latest results: [REPORT-2026-12-29.md](REPORT-2026-12-29.md).

**This is a local test. It does not close SEC-G1-01**, which needs the same attack
against a hosted project.

## Run it

```bash
pip install -r backend/requirements.txt
evidence/two-tenant/run.sh        # PYTHON=/path/to/python to choose an interpreter
```

It needs Docker and free ports 8000 and 8001, and takes under a minute once the images
are downloaded. It exits non-zero if any check fails or any weakened rule goes unnoticed.
Keys are generated per run in a temporary folder and removed afterwards. Every address is
hard-coded to `127.0.0.1`, because the test empties the AEOS tables it runs against.

| File | Purpose |
| --- | --- |
| `run.sh` | Starts the stack, applies `backend/supabase/migrations/`, runs the backend and the attack, removes the stack |
| `attack.py` | The attacks, positive controls and negative controls |
| `schema_fingerprint.sql` | Read-only hashes of policies, grants, functions, triggers and constraints, to compare with a hosted project |
| `genkeys.py`, `nginx.conf` | Throwaway ES256 key; gateway routing |

It is not part of CI.
