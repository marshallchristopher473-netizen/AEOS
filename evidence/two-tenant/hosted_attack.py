#!/usr/bin/env python3
"""Two-tenant attack against a HOSTED staging project, with real sign-ins. Synthetic accounts only.

Run it yourself: it prompts for each password without echoing it, and never prints or
saves passwords or tokens. Standard library only; needs Python 3.9 or later.

It is built to leave staging unchanged. Update and delete attempts reuse the row's current
values and carry `max-affected=0`, so PostgREST rolls back any that would have succeeded.
A refused insert writes nothing; an insert that succeeds is a failure and is reported.
"""

import argparse
import base64
import getpass
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

SYNTHETIC_DOMAIN = "example.com"  # reserved for documentation: cannot belong to a real person
# Table -> a text column for the update attempt.
TABLES = {
    "organizations": "name",
    "schools": "name",
    "users": "full_name",
    "students": "first_name",
    "assessments": "title",
    "assessment_results": "status",
    "ai_recommendations": "recommendation_text",
    "intervention_plans": "title",
    "intervention_actions": "description",
    "progress_events": "event_message",
    "audit_logs": "action",
    "ai_feedback_requests": "response_text",
    "ai_feedback_drafts": "draft_text",
    "ai_feedback_decisions": "approved_text",
}
BACKEND_LISTS = {
    "/students": "students",
    "/assessments": "assessments",
    "/assessment-results": "assessment_results",
    "/intervention-plans": "intervention_plans",
}
ROLLBACK = "return=representation, handling=strict, max-affected=0"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect could forward a token to another host, so never follow one."""

    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def call(method, url, headers, body=None):
    data = None if body is None else json.dumps(body).encode()
    headers = {**headers, "Content-Type": "application/json", "User-Agent": "aeos-two-tenant-test"}
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with OPENER.open(request, timeout=30) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    except urllib.error.URLError as error:
        raise SystemExit(f"Cannot reach {urllib.parse.urlsplit(url).netloc}: {error.reason}")
    try:
        return status, json.loads(raw) if raw else None
    except ValueError:
        return status, None


def code_of(body):
    return body.get("code") if isinstance(body, dict) else None


class Suite:
    def __init__(self, supabase_url, anon_key, backend_url):
        self.rest_url, self.auth_url = f"{supabase_url}/rest/v1", f"{supabase_url}/auth/v1"
        self.anon_key, self.backend_url = anon_key, backend_url
        self.results, self.untested = [], []

    def check(self, group, name, passed, status="", code=None):
        self.results.append((group, name, bool(passed), f"HTTP {status} {code or ''}".strip()))

    def rest(self, token, method, path, body=None, prefer=None):
        headers = {"apikey": self.anon_key}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if prefer:
            headers["Prefer"] = prefer
        return call(method, f"{self.rest_url}/{path}", headers, body)

    def api(self, token, method, path, body=None):
        return call(method, self.backend_url + path, {"Authorization": f"Bearer {token}"}, body)

    def sign_in(self, email, password):
        status, body = call(
            "POST",
            f"{self.auth_url}/token?grant_type=password",
            {"apikey": self.anon_key},
            {"email": email, "password": password},
        )
        if status != 200:
            reason = (body or {}).get("error_code") or (body or {}).get("msg") or "no reason given"
            raise SystemExit(f"Sign-in failed for {email}: HTTP {status} ({reason}). Nothing was tested.")
        token, subject = body["access_token"], body["user"]["id"]
        status, rows = self.rest(token, "GET", f"users?select=*&auth_user_id=eq.{subject}")
        if status != 200 or len(rows) != 1:
            raise SystemExit(f"{email} is not linked to exactly one AEOS user. Nothing was tested.")
        return {"email": email, "token": token, "id": rows[0]["id"], "org": rows[0]["organization_id"],
                "role": rows[0]["role"]}  # fmt: skip

    def visible(self, who):
        """Every row this account can read. Raises rather than treating an error as 'no rows'."""
        found = {}
        for table in TABLES:
            status, rows = self.rest(who["token"], "GET", f"{table}?select=*&order=id")
            if status != 200 or not isinstance(rows, list):
                raise SystemExit(f"Could not list {table} as {who['email']}: HTTP {status}. Stopping.")
            found[table] = rows
        return found

    def owned(self, who, table, row, seen):
        if table == "intervention_actions":
            return row["intervention_plan_id"] in {plan["id"] for plan in seen["intervention_plans"]
                                                   if plan["organization_id"] == who["org"]}  # fmt: skip
        return row["id" if table == "organizations" else "organization_id"] == who["org"]

    def own_rows(self, who, seen):
        """Only rows of this account's organization: if a rule is broken, it can see others too."""
        return {table: [row for row in rows if self.owned(who, table, row, seen)] for table, rows in seen.items()}

    def attack(self, attacker, victim, seen, theirs):
        mine = self.own_rows(attacker, seen)
        token, label = attacker["token"], f"{attacker['email'].split('@')[0]} -> {victim['email'].split('@')[0]}"
        for table, column in TABLES.items():
            self.check("read", f"{label}: list {table} shows only own organization",
                       len(mine[table]) == len(seen[table]))  # fmt: skip
            if not theirs[table]:
                self.untested.append(f"{label}: {table} by id (victim account sees no row to target)")
                continue
            row = theirs[table][0]
            status, body = self.rest(token, "GET", f"{table}?id=eq.{row['id']}")
            self.check("read", f"{label}: read {table} by id", status == 200 and body == [], status, code_of(body))
            for method, change in (("PATCH", {column: row[column]}), ("DELETE", None)):
                status, body = self.rest(token, method, f"{table}?id=eq.{row['id']}", change, ROLLBACK)
                self.check("write", f"{label}: {method} {table} by id",
                           (status == 200 and body == []) or (status == 403 and code_of(body) == "42501"),
                           status, code_of(body))  # fmt: skip
        self.inserts(token, label, attacker, victim, theirs)
        own_student = f"students?id=eq.{mine['students'][0]['id']}"
        for name, path, change in (
            ("move own student to victim", own_student, {"organization_id": victim["org"]}),
            ("move self to victim as admin", f"users?id=eq.{attacker['id']}",
             {"organization_id": victim["org"], "role": "admin"}),
        ):  # fmt: skip
            status, body = self.rest(token, "PATCH", path, change, ROLLBACK)
            # 42501 is a refusal by policy; an empty result means no row was open to change.
            self.check("write", f"{label}: {name}",
                       code_of(body) == "42501" or (status == 200 and body == [])
                       or (status == 400 and code_of(body) == "23514"), status, code_of(body))  # fmt: skip
        status, body = self.rest(token, "POST", "rpc/aeos_has_org_access", {"target_organization_id": victim["org"]})
        self.check("read", f"{label}: access helper says no", status == 200 and body is False, status)
        if self.backend_url:
            self.backend(token, label, attacker, mine, theirs)

    def inserts(self, token, label, attacker, victim, theirs):
        student, org = theirs["students"][0]["id"], victim["org"]
        for actor, how in ((attacker["id"], "as self"), (victim["id"], "posing as victim")):
            bodies = {
                "schools": {"organization_id": org, "name": "PROBE"},
                "students": {"organization_id": org, "first_name": "PROBE", "last_name": "PROBE", "created_by": actor},
                "assessments": {"organization_id": org, "student_id": student, "created_by": actor,
                                "title": "PROBE", "assessment_type": "PROBE"},
                "intervention_plans": {"organization_id": org, "student_id": student, "created_by": actor,
                                       "title": "PROBE"},
                "progress_events": {"organization_id": org, "student_id": student, "actor_id": actor,
                                    "event_type": "progress_logged", "event_message": "PROBE"},
            }  # fmt: skip
            if theirs["assessments"]:
                assessment = theirs["assessments"][0]
                bodies["assessment_results"] = {"organization_id": org, "assessment_id": assessment["id"],
                                                "student_id": assessment["student_id"], "created_by": actor}  # fmt: skip
                bodies["ai_recommendations"] = {"organization_id": org, "assessment_id": assessment["id"],
                    "created_by": actor, "model_name": "PROBE", "recommendation_text": "PROBE"}  # fmt: skip
            if theirs["intervention_plans"]:
                bodies["intervention_actions"] = {"intervention_plan_id": theirs["intervention_plans"][0]["id"],
                                                  "action_type": "PROBE", "description": "PROBE"}  # fmt: skip
            for table, body in bodies.items():
                status, answer = self.rest(token, "POST", table, body, "return=minimal")
                self.check("write", f"{label}: insert {table} {how}",
                           status == 403 and code_of(answer) == "42501", status, code_of(answer))  # fmt: skip

    def backend(self, token, label, attacker, mine, theirs):
        for path, table in BACKEND_LISTS.items():
            status, rows = self.api(token, "GET", path)
            listed = status == 200 and isinstance(rows, list)
            self.check("backend", f"{label}: GET {path} shows only own organization",
                       listed and all(row["organization_id"] == attacker["org"] for row in rows), status)  # fmt: skip
            if mine[table]:
                self.check("control", f"{label}: GET {path} returns own rows", listed and rows, status)
            if theirs[table]:
                status, _ = self.api(token, "GET", f"{path}/{theirs[table][0]['id']}")
                self.check("backend", f"{label}: GET {path}/<victim id>", status == 404, status)
        posts = [("/assessments", {"student_id": theirs["students"][0]["id"], "title": "PROBE", "assessment_type": "PROBE"}),
                 ("/intervention-plans", {"student_id": theirs["students"][0]["id"], "title": "PROBE"})]  # fmt: skip
        if theirs["assessments"]:
            posts.append(("/assessment-results", {"assessment_id": theirs["assessments"][0]["id"]}))
        for path, body in posts:
            status, _ = self.api(token, "POST", path, body)
            self.check("backend", f"{label}: POST {path} on victim record", status in (403, 404), status)
        if theirs["intervention_plans"]:
            plan = theirs["intervention_plans"][0]["id"]
            status, _ = self.api(token, "GET", f"/intervention-plans/{plan}/audit-events")
            self.check("backend", f"{label}: read victim plan audit trail", status in (403, 404), status)

    def bad_tokens(self, account, other):
        header, payload, signature = account["token"].split(".")
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))

        def encode(value):
            return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()

        victim_payload = other["token"].split(".")[1]
        forged = {
            "victim's claims with attacker's signature": f"{header}.{victim_payload}.{signature}",
            "unsigned token": f"{encode({'alg': 'none', 'typ': 'JWT'})}.{encode(claims)}.",
        }
        for name, token in forged.items():
            status, _ = self.rest(token, "GET", "students?select=id")
            self.check("token", f"REST refuses {name}", status == 401, status)
            if self.backend_url:
                status, _ = self.api(token, "GET", "/students")
                self.check("token", f"backend refuses {name}", status == 401, status)
        for table in TABLES:
            status, body = self.rest(None, "GET", f"{table}?select=id")
            self.check("token", f"anonymous list {table} is empty", status == 200 and body == [], status)


def base_url(text):
    url = urllib.parse.urlsplit(text.strip().rstrip("/"))
    local = url.scheme == "http" and url.hostname == "127.0.0.1"
    if not url.netloc or url.path or url.username or not (url.scheme == "https" or local):
        raise argparse.ArgumentTypeError("use a plain https:// address with no path")
    return f"{url.scheme}://{url.netloc}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--supabase-url", required=True, type=base_url)
    parser.add_argument("--anon-key", required=True, help="the public (publishable or anon) key")
    parser.add_argument("--backend-url", type=base_url, help="also attack the AEOS API at this address")
    parser.add_argument("--account", action="append", metavar="EMAIL",
                        help="synthetic account to sign in; repeat it, covering two organizations")  # fmt: skip
    args = parser.parse_args()
    emails = args.account or [
        f"{name}@aeos-staging.example.com" for name in ("pilot.teacher", "pilot.admin", "orgb.teacher")
    ]
    for email in emails:
        domain = email.rpartition("@")[2]
        if domain != SYNTHETIC_DOMAIN and not domain.endswith("." + SYNTHETIC_DOMAIN):
            parser.error(f"only synthetic @{SYNTHETIC_DOMAIN} accounts are allowed, not {email}")

    suite = Suite(args.supabase_url, args.anon_key, args.backend_url)
    print("Passwords are not shown as you type.")
    accounts = [suite.sign_in(email, getpass.getpass(f"Password for {email}: ")) for email in emails]
    try:
        if len({account["org"] for account in accounts}) < 2:
            raise SystemExit("The accounts are all in one organization. Nothing was tested.")
        before = {account["id"]: suite.visible(account) for account in accounts}
        for account in accounts:
            for table in ("organizations", "users", "students"):
                suite.check("control", f"{account['email']} sees own {table}", before[account["id"]][table])
            if not suite.own_rows(account, before[account["id"]])["students"]:
                raise SystemExit(f"{account['email']} sees no student, so there is nothing to attack.")
        for attacker in accounts:
            for victim in accounts:
                if attacker["org"] != victim["org"]:
                    targets = suite.own_rows(victim, before[victim["id"]])
                    suite.attack(attacker, victim, before[attacker["id"]], targets)
        first = accounts[0]
        suite.bad_tokens(first, next(a for a in accounts if a["org"] != first["org"]))
        for account in accounts:
            suite.check("unchanged", f"{account['email']}: every visible row is the same as before",
                        suite.visible(account) == before[account["id"]])  # fmt: skip
    finally:
        for account in accounts:
            call("POST", f"{suite.auth_url}/logout?scope=local",
                 {"apikey": suite.anon_key, "Authorization": f"Bearer {account['token']}"})  # fmt: skip

    failures = [result for result in suite.results if not result[2]]
    print("\n--- results (safe to share: no passwords, tokens or keys) ---")
    for group in dict.fromkeys(result[0] for result in suite.results):
        outcomes = [result[2] for result in suite.results if result[0] == group]
        print(f"{group:10} passed {sum(outcomes):4}  failed {len(outcomes) - sum(outcomes)}")
    for group, name, _, detail in failures:
        print(f"  FAIL [{group}] {name} ({detail})")
    for item in suite.untested:
        print(f"  not tested: {item}")
    if not args.backend_url:
        print("  not tested: the AEOS backend (no --backend-url)")
    print(f"VERDICT: {'FAIL' if failures else 'PASS'} ({len(suite.results)} checks, {len(failures)} failed)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
