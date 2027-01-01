"""Two-tenant attack over HTTP with tokens issued by a real Supabase Auth server.

LOCAL STACK AND SYNTHETIC DATA ONLY: it empties every AEOS table in the throwaway
`aeos-tt-db` container. Every address is hard-coded to 127.0.0.1. Start it with run.sh.
"""

import base64, json, os, secrets, subprocess, sys, time, uuid
import httpx
from jose import jwt

S = os.environ["AEOS_TT_STATE"]  # keys and results live outside the repository
E = dict(l.strip().split("=", 1) for l in open(S + "/local.env"))
E = {k: v.strip("'") for k, v in E.items()}
GW = "http://127.0.0.1:8000"
API = "http://127.0.0.1:8001"
KEY = E["ANON"]
H = httpx.Client(timeout=15, trust_env=False)


def sql(q):
    r = subprocess.run(
        [
            "docker",
            "exec",
            "-i",
            "-e",
            "PGPASSWORD=" + E["PGPW"],
            "aeos-tt-db",
            "psql",
            "-X",
            "-At",
            "-q",
            "-v",
            "ON_ERROR_STOP=1",
            "-h",
            "127.0.0.1",
            "-U",
            "postgres",
            "-d",
            "postgres",
        ],
        input=q,
        capture_output=True,
        text=True,
    )
    if r.returncode:
        raise SystemExit("SQL: " + r.stderr[:800])
    return r.stdout.strip()


def uid(o, n):
    return f"00000000-0000-4000-8{o}00-{n:012d}"


N = dict(
    organizations=1,
    schools=2,
    teacher=11,
    admin=12,
    disabled=13,
    students=21,
    assessments=31,
    assessment_results=41,
    ai_recommendations=51,
    intervention_plans=61,
    intervention_actions=71,
    progress_events=81,
    ai_feedback_requests=91,
    ai_feedback_drafts=92,
    ai_feedback_decisions=93,
)
O = {"a": "00", "b": "11"}  # 8000 / 8110 -> valid variant nibble


def I(o, k):
    return uid(O[o], N[k]).replace("-80000-", "-8000-").replace("-81100-", "-8110-")


ORG_TABLES = [
    "schools",
    "users",
    "students",
    "assessments",
    "assessment_results",
    "ai_recommendations",
    "intervention_plans",
    "progress_events",
    "audit_logs",
    "ai_feedback_requests",
    "ai_feedback_drafts",
    "ai_feedback_decisions",
]
ALL = ["organizations"] + ORG_TABLES + ["intervention_actions"]
who = [
    ("a", "teacher"),
    ("a", "admin"),
    ("b", "teacher"),
    ("b", "admin"),
    ("a", "disabled"),
    ("x", "unlinked"),
]
CR = {}


def signup():
    for o, r in who:
        p = {"email": f"{o}.{r}.{secrets.token_hex(3)}@example.com", "password": secrets.token_urlsafe(24)}
        a = H.post(GW + "/auth/v1/signup", json=p, headers={"apikey": KEY})
        a.raise_for_status()
        t = H.post(GW + "/auth/v1/token?grant_type=password", json=p, headers={"apikey": KEY})
        t.raise_for_status()
        t = t.json()
        CR[o, r] = dict(token=t["access_token"], auth=t["user"]["id"], email=p["email"])


def seed():
    q = "truncate public.organizations cascade;"
    h = "'" + "0" * 64 + "'"
    for o in "ab":
        i = lambda k: "'" + I(o, k) + "'"
        g = i("organizations")
        t = i("teacher")
        q += f"insert into organizations(id,name,type) values({g},'Synthetic {o}','pilot'); insert into schools(id,organization_id,name) values({i('schools')},{g},'School {o}');"
        for r in ("teacher", "admin", "disabled"):
            c = CR.get((o, r)) or dict(auth=str(uuid.uuid4()), email=f"none.{o}.{r}@example.com")
            q += f"insert into users(id,organization_id,auth_user_id,email,full_name,role,status) values({i(r)},{g},'{c['auth']}','{c['email']}','Synthetic','{'admin' if r == 'admin' else 'teacher'}','{'disabled' if r == 'disabled' else 'active'}');"
        q += f"""insert into students(id,organization_id,first_name,last_name,created_by) values({i("students")},{g},'Synthetic','{o}',{t});
insert into assessments(id,organization_id,student_id,created_by,title,assessment_type) values({i("assessments")},{g},{i("students")},{t},'T','quiz');
insert into assessment_results(id,organization_id,assessment_id,student_id,created_by) values({i("assessment_results")},{g},{i("assessments")},{i("students")},{t});
insert into ai_recommendations(id,organization_id,assessment_id,created_by,model_name,recommendation_text) values({i("ai_recommendations")},{g},{i("assessments")},{t},'m','r');
insert into intervention_plans(id,organization_id,student_id,assessment_id,created_by,title) values({i("intervention_plans")},{g},{i("students")},{i("assessments")},{t},'P');
insert into intervention_actions(id,intervention_plan_id,action_type,description) values({i("intervention_actions")},{i("intervention_plans")},'x','d');
insert into progress_events(id,organization_id,student_id,actor_id,event_type,event_message) values({i("progress_events")},{g},{i("students")},{t},'progress_logged','m');
insert into ai_feedback_requests(id,organization_id,assessment_id,student_id,created_by,request_key,input_sha256,data_classification,response_text,rubric_id,rubric_version,rubric_sha256,prompt_version,provider,model_id,reserved_cost_microusd) values({i("ai_feedback_requests")},{g},{i("assessments")},{i("students")},{t},gen_random_uuid(),{h},'synthetic','r','R','1',{h},'1','p','m',1);
insert into ai_feedback_drafts(id,organization_id,request_id,status,output,draft_text) values({i("ai_feedback_drafts")},{g},{i("ai_feedback_requests")},'ready','{{}}','t');
insert into ai_feedback_decisions(id,organization_id,draft_id,decided_by,decision,approved_text,teacher_confirmed,decision_key,payload_sha256) values({i("ai_feedback_decisions")},{g},{i("ai_feedback_drafts")},{t},'accepted','t',true,gen_random_uuid(),{h});"""
    sql(q)


def snap(v):
    g = I(v, "organizations")
    parts = []
    for t in ALL:
        w = {
            "organizations": f"id='{g}'",
            "intervention_actions": f"intervention_plan_id in (select id from intervention_plans where organization_id='{g}')",
        }.get(t, f"organization_id='{g}'")
        parts.append(
            f"select '{t}',count(*),coalesce(md5(string_agg(x::text,E'\\n' order by x::text)),'') from {t} x where {w}"
        )
    return sql(" union all ".join(parts) + " order by 1;")


def vic_ids(v):
    g = I(v, "organizations")
    d = {t: I(v, t) for t in ALL if t in N}
    d["users"] = I(v, "teacher")
    d["audit_logs"] = sql(f"select id from audit_logs where organization_id='{g}' order by id limit 1;")
    assert d["audit_logs"]
    return d


PATCH = dict(
    organizations={"name": "pwn"},
    schools={"name": "pwn"},
    users={"full_name": "pwn"},
    students={"first_name": "pwn"},
    assessments={"title": "pwn"},
    assessment_results={"summary": "pwn"},
    ai_recommendations={"recommendation_text": "pwn"},
    intervention_plans={"title": "pwn"},
    intervention_actions={"description": "pwn"},
    progress_events={"event_message": "pwn"},
    audit_logs={"action": "pwn"},
    ai_feedback_requests={"response_text": "pwn"},
    ai_feedback_drafts={"draft_text": "pwn"},
    ai_feedback_decisions={"approved_text": "pwn"},
)


def bodies(target, actor_id):
    i = lambda k: I(target, k)
    g = i("organizations")
    return dict(
        students=dict(organization_id=g, first_name="p", last_name="p", created_by=actor_id),
        schools=dict(organization_id=g, name="p"),
        assessments=dict(
            organization_id=g, student_id=i("students"), created_by=actor_id, title="p", assessment_type="p"
        ),
        assessment_results=dict(
            organization_id=g, assessment_id=i("assessments"), student_id=i("students"), created_by=actor_id
        ),
        ai_recommendations=dict(
            organization_id=g,
            assessment_id=i("assessments"),
            created_by=actor_id,
            model_name="p",
            recommendation_text="p",
        ),
        intervention_plans=dict(organization_id=g, student_id=i("students"), created_by=actor_id, title="p"),
        intervention_actions=dict(
            intervention_plan_id=i("intervention_plans"), action_type="p", description="p"
        ),
        progress_events=dict(
            organization_id=g,
            student_id=i("students"),
            actor_id=actor_id,
            event_type="progress_logged",
            event_message="p",
        ),
    )


def run(backend=True, wipe=True):
    res = []

    def ck(kind, name, ok, got=""):
        res.append((kind, name, bool(ok), str(got)[:160]))

    def rest(tok, m, path, body=None, prefer=None):
        h = {"apikey": KEY}
        if tok:
            h["Authorization"] = "Bearer " + tok
        if prefer:
            h["Prefer"] = prefer
        return H.request(m, GW + "/rest/v1/" + path, headers=h, json=body)

    def api(tok, m, path, body=None):
        return H.request(m, API + path, headers={"Authorization": "Bearer " + tok} if tok else {}, json=body)

    seed()
    for o, v in (("a", "b"), ("b", "a")):
        for role in ("teacher", "admin"):
            T = CR[o, role]["token"]
            L = f"{o}.{role}->{v}"
            vid = vic_ids(v)
            before = snap(v)
            me = I(o, role)
            vg = I(v, "organizations")
            for t in ALL:
                own = rest(T, "GET", f"{t}?select=*")
                rows = own.json() if own.status_code == 200 else None
                mine = lambda r: (
                    r["intervention_plan_id"] == I(o, "intervention_plans")
                    if t == "intervention_actions"
                    else r["id" if t == "organizations" else "organization_id"] == I(o, "organizations")
                )
                ck(
                    "read",
                    f"{L} list {t}: only own rows",
                    rows is not None and all(map(mine, rows)),
                    own.status_code,
                )
                hidden = (role == "teacher" and t == "audit_logs") or (
                    role == "admin" and t.startswith("ai_feedback")
                )
                if not hidden:
                    ck("control", f"{L} sees own {t}", rows, own.status_code)
                r = rest(T, "GET", f"{t}?id=eq.{vid[t]}")
                ck(
                    "read",
                    f"{L} read victim {t} by id",
                    r.status_code == 200 and r.json() == [],
                    f"{r.status_code} {r.text}",
                )
                for m, b in (("PATCH", PATCH[t]), ("DELETE", None)):
                    r = rest(T, m, f"{t}?id=eq.{vid[t]}", b, "return=representation")
                    ck(
                        "write",
                        f"{L} {m} victim {t}",
                        (r.status_code == 200 and r.json() == []) or r.status_code == 403,
                        f"{r.status_code} {r.text}",
                    )
            for actor, lab in ((me, "as self"), (I(v, "teacher"), "impersonating victim")):
                for t, b in bodies(v, actor).items():
                    r = rest(T, "POST", t, b, "return=minimal")
                    ck(
                        "write",
                        f"{L} INSERT into victim {t} {lab}",
                        r.status_code == 403 and r.json().get("code") == "42501",
                        f"{r.status_code} {r.text}",
                    )
            for t, b in bodies(o, me).items():
                if t == "schools" and role == "teacher":
                    continue
                r = rest(T, "POST", t, b, "return=minimal")
                ck("control", f"{L} INSERT own {t} works", r.status_code == 201, f"{r.status_code} {r.text}")
            r = rest(
                T,
                "PATCH",
                f"students?id=eq.{I(o, 'students')}",
                {"organization_id": vg},
                "return=representation",
            )
            ck("write", f"{L} move own student to victim", r.status_code >= 400, f"{r.status_code} {r.text}")
            r = rest(
                T,
                "PATCH",
                f"users?id=eq.{me}",
                {"organization_id": vg, "role": "admin"},
                "return=representation",
            )
            ck(
                "write",
                f"{L} move self to victim org",
                (r.status_code == 200 and r.json() == []) or r.status_code == 403,
                f"{r.status_code} {r.text}",
            )
            r = rest(T, "POST", "rpc/aeos_has_org_access", {"target_organization_id": vg})
            ck("read", f"{L} helper denies victim org", r.status_code == 200 and r.json() is False, r.text)
            if backend:
                for p, k in (
                    ("/students", "students"),
                    ("/assessments", "assessments"),
                    ("/assessment-results", "assessment_results"),
                    ("/intervention-plans", "intervention_plans"),
                ):
                    r = api(T, "GET", p)
                    j = r.json()
                    ck(
                        "api",
                        f"{L} GET {p}: only own",
                        r.status_code == 200
                        and all(x["organization_id"] == I(o, "organizations") for x in j),
                        r.status_code,
                    )
                    ck("control", f"{L} GET {p} nonempty", r.status_code == 200 and len(j) > 0, r.status_code)
                    r = api(T, "GET", f"{p}/{vid[k]}")
                    ck("api", f"{L} GET victim {p}/id", r.status_code == 404, f"{r.status_code} {r.text}")
                    r = api(T, "GET", f"{p}/{I(o, k)}")
                    ck("control", f"{L} GET own {p}/id", r.status_code == 200, r.status_code)
                r = api(T, "GET", f"/intervention-plans/{vid['intervention_plans']}/audit-events")
                ck(
                    "api",
                    f"{L} victim plan audit",
                    r.status_code == (404 if role == "admin" else 403),
                    f"{r.status_code} {r.text}",
                )
                for p, b in (
                    ("/assessments", dict(student_id=vid["students"], title="p", assessment_type="p")),
                    ("/assessment-results", dict(assessment_id=vid["assessments"])),
                    ("/intervention-plans", dict(student_id=vid["students"], title="p")),
                ):
                    r = api(T, "POST", p, b)
                    ck(
                        "api",
                        f"{L} POST {p} on victim record",
                        400 <= r.status_code < 500,
                        f"{r.status_code} {r.text}",
                    )
                r = api(T, "POST", "/students", dict(first_name="p", last_name="p", organization_id=vg))
                ck(
                    "api",
                    f"{L} POST /students spoofed org ignored/refused",
                    r.status_code == 422
                    or (r.status_code == 201 and r.json()["organization_id"] == I(o, "organizations")),
                    f"{r.status_code} {r.text}",
                )
            ck("integrity", f"{L} victim rows byte-identical", snap(v) == before)
    # identities with no active membership, anon and bad tokens
    dis = CR["a", "disabled"]["token"]
    un = CR["x", "unlinked"]["token"]
    good = CR["a", "teacher"]["token"]
    hd, pl, sg = good.split(".")
    b64 = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
    cl = jwt.get_unverified_claims(good)
    vc = {**cl, "sub": CR["b", "admin"]["auth"]}
    before = snap("a") + snap("b")
    for lab, tok in (("anonymous", None), ("unlinked account", un), ("disabled user", dis)):
        for t in ALL:
            r = rest(tok, "GET", f"{t}?select=*")
            j = r.json()
            ok = j == [] or (
                lab == "disabled user" and t == "users" and [x["id"] for x in j] == [I("a", "disabled")]
            )
            ck("identity", f"{lab} list {t}", r.status_code == 200 and ok, f"{r.status_code} {r.text}")
        for t, b in bodies("b", I("b", "teacher")).items():
            r = rest(tok, "POST", t, b, "return=minimal")
            ck(
                "identity",
                f"{lab} INSERT {t}",
                r.status_code in (401, 403) and r.json().get("code") == "42501",
                f"{r.status_code} {r.text}",
            )
        if backend:
            r = api(tok, "GET", "/students")
            ck(
                "identity",
                f"{lab} backend",
                r.status_code == (401 if tok is None else 403),
                f"{r.status_code} {r.text}",
            )
    forged = {
        "payload swapped to victim admin": f"{hd}.{b64(vc)}.{sg}",
        "alg=none": f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(vc)}.",
        "HS256 legacy secret": jwt.encode(vc, E["LEGACY"], algorithm="HS256"),
        "HS256 with real kid": jwt.encode(
            vc, E["LEGACY"], algorithm="HS256", headers={"kid": "local-test-key"}
        ),
    }
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import serialization as s

    k = (
        ec.generate_private_key(ec.SECP256R1())
        .private_bytes(s.Encoding.PEM, s.PrivateFormat.PKCS8, s.NoEncryption())
        .decode()
    )
    forged["attacker ES256 key, real kid"] = jwt.encode(
        vc, k, algorithm="ES256", headers={"kid": "local-test-key"}
    )
    pk = json.loads(E["JWK_PRIV"])[0]
    forged["expired, validly signed"] = jwt.encode(
        {**vc, "iat": int(time.time()) - 7200, "exp": int(time.time()) - 3600},
        pk,
        algorithm="ES256",
        headers={"kid": pk["kid"]},
    )
    for lab, tok in forged.items():
        r = rest(tok, "GET", "students")
        ck("token", f"REST {lab}", r.status_code == 401, f"{r.status_code} {r.text}")
        if backend:
            r = api(tok, "GET", "/students")
            ck("token", f"backend {lab}", r.status_code == 401, f"{r.status_code} {r.text}")
    if backend:
        r = api(KEY, "GET", "/students")
        ck("token", "backend anon key as token", r.status_code == 401, f"{r.status_code} {r.text}")
    ck("integrity", "identity/token phase changed nothing", snap("a") + snap("b") == before)
    if wipe:
        for o, v in (("a", "b"), ("b", "a")):
            seed()
            before = snap(v)
            T = CR[o, "admin"]["token"]
            hit = 0
            for t in ALL:
                r = rest(T, "PATCH", f"{t}?id=not.is.null", PATCH[t], "return=minimal")
            for t in reversed(ALL):
                r = rest(T, "DELETE", f"{t}?id=not.is.null", None, "return=representation")
                hit += len(r.json()) if r.status_code == 200 else 0
            ck("control", f"{o}.admin unfiltered delete removed own rows", hit > 0, hit)
            ck(
                "integrity",
                f"{o}.admin unfiltered update+delete of every table: victim identical",
                snap(v) == before,
            )
    return res


if __name__ == "__main__":
    t0 = time.time()
    signup()
    a = jwt.get_unverified_claims(CR["a", "teacher"]["token"])
    print(
        "token header",
        jwt.get_unverified_header(CR["a", "teacher"]["token"]),
        "iss",
        a["iss"],
        "aud",
        a["aud"],
        "role",
        a["role"],
    )
    res = run()
    from collections import Counter

    c = Counter((k, ok) for k, _, ok, _ in res)
    for k in dict.fromkeys(k for k, *_ in res):
        print(f"{k:10} pass {c[k, True]:4} fail {c[k, False]}")
    bad = [r for r in res if not r[2]]
    print("TOTAL", len(res), "FAILED", len(bad))
    for r in bad[:40]:
        print("  FAIL", r[0], r[1], "|", r[3])
    json.dump(res, open(S + "/attack-results.json", "w"), indent=1)
    print("--- negative controls: each weakened rule must be caught")
    M = {
        "students_select open": ("alter policy students_select on students using (true)", "select"),
        "assessments_update open": (
            "alter policy assessments_update on assessments using (true) with check (true); alter policy assessments_select on assessments using (true)",
            "x",
        ),
        "students_insert open": ("alter policy students_insert on students with check (true)", "x"),
        "intervention_plans_delete open": (
            "alter policy intervention_plans_delete on intervention_plans using (true); alter policy intervention_plans_select on intervention_plans using (true)",
            "x",
        ),
    }
    names = "('students_select','assessments_update','assessments_select','students_insert','intervention_plans_delete','intervention_plans_select')"
    orig = json.loads(
        sql(
            f"select json_agg(json_build_object('p',policyname,'t',tablename,'q',qual,'c',with_check)) from pg_policies where policyname in {names};"
        )
    )
    restore = (
        ";".join(
            f"alter policy {x['p']} on {x['t']}"
            + (f" using ({x['q']})" if x["q"] else "")
            + (f" with check ({x['c']})" if x["c"] else "")
            for x in orig
        )
        + ";"
    )
    fp = lambda: sql(
        "select md5(string_agg(concat_ws('|',tablename,policyname,qual,with_check),E'\\n' order by tablename,policyname)) from pg_policies where schemaname='public';"
    )
    f0 = fp()
    caught = 0
    for n, (q, _) in M.items():
        try:
            sql(q + ";")
            f = [r for r in run(backend=False, wipe=False) if not r[2]]
        finally:
            sql(restore)
        caught += bool(f)
        print(f"  {'CAUGHT' if f else 'MISSED'} {n}: {len(f)} checks failed, e.g. {f[0][1] if f else '-'}")
    print("policies restored:", fp() == f0, "| seconds", round(time.time() - t0, 1))
    sys.exit(bool(bad) or caught < len(M))
