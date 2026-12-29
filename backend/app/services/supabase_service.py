"""Database clients, by whose authority they act with.

`get_supabase_user_client` is the default for every business route and for the
login lookup. It sends the caller's own verified token, so PostgreSQL row-level
security decides what the request may read or write even if an application
filter is missing.

`get_supabase_admin_client` holds the service-role key, which bypasses
row-level security. No database policy lets a signed-in user make the writes
below, so four routes use it for that one job each and for nothing else:

    GET  /students/{student_id}                         student.view audit row
    POST /ai-feedback/drafts                            reserve and save the draft
    POST /ai-feedback/drafts/{draft_id}/decisions       save the decision
    POST /ai-feedback/drafts/{draft_id}/intervention-plan  save the plan

`tests/test_database_access.py` fails if a route is added to this list or if
one of these routes does anything else with the key.
"""

from functools import lru_cache
from typing import Iterator, Optional

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials
from postgrest import SyncPostgrestClient
from supabase import create_client, Client

from app.core.auth import get_current_user, security_scheme, unauthorized
from app.core.config import SUPABASE_URL, SUPABASE_ANON_KEY, SUPABASE_SERVICE_ROLE_KEY


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        raise RuntimeError("Supabase URL and anon key must be configured")

    return create_client(SUPABASE_URL, SUPABASE_ANON_KEY)


def get_supabase_user_client(
    claims: dict = Depends(get_current_user),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
) -> Iterator[SyncPostgrestClient]:
    """A database client that acts as the signed-in user, for one request.

    Never cache or share it: it carries one person's token, so a shared client
    would run another person's request with that access.
    """
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        raise RuntimeError("Supabase URL and anon key must be configured")

    # The database switches to the role named in the token. Only the ordinary
    # signed-in role is subject to the tenant policies.
    if claims.get("role") != "authenticated":
        raise unauthorized("JWT is not a signed-in user's token")

    with SyncPostgrestClient(
        f"{SUPABASE_URL.rstrip('/')}/rest/v1",
        headers={
            "apikey": SUPABASE_ANON_KEY,
            "Authorization": f"Bearer {credentials.credentials}",
        },
    ) as client:
        yield client


@lru_cache(maxsize=1)
def get_supabase_admin_client() -> Client:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError("Supabase service role key must be configured")

    return create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
