"""
Executes the 13 previously-Blocked test cases against a LOCAL stack:
  Spring Boot  : http://localhost:8080   (DB = local docker Postgres on 5433)
  FastAPI      : http://localhost:8000   (stopped/started by the caller for TC-ERR-02)
Only test accounts created by this script are touched. No existing user data is modified.
Usage:
  python run_backend_tests.py phase1   # FastAPI must be DOWN  -> TC-ERR-02
  python run_backend_tests.py phase2   # FastAPI must be UP    -> all other API cases
Results are appended to backend_test_results.json
"""
import json, os, sys, time, uuid, datetime
import requests
import psycopg

BE = "http://localhost:8080"
PDF_DIR = r"d:\AI Recruitment Assistant\CV-generator-project--main\data\synthetic_cv_pdfs"
OUT = os.path.join(os.path.dirname(__file__), "backend_test_results.json")
DB = dict(host="localhost", port=5433, dbname="cv_recruitment_db", user="postgres",
          password=os.environ["POSTGRES_PASSWORD"])
RUN = uuid.uuid4().hex[:6]
PWD = "Tst" + uuid.uuid4().hex[:8]

results = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}


def rec(tc, expected, actual, status, evidence):
    results[tc] = {"expected": expected, "actual": actual, "status": status,
                   "evidence": evidence, "executed_at": datetime.datetime.now().isoformat(timespec="seconds")}
    print(f"{tc}: {status} | {actual}")


def body(r):
    try:
        return r.json()
    except Exception:
        return r.text[:300]


def register(email, role, full, company=None, pwd=PWD):
    return requests.post(f"{BE}/api/auth/register", json={"email": email, "password": pwd, "fullName": full,
                                                          "role": role, "companyName": company}, timeout=30)


def login(email, pwd=PWD):
    r = requests.post(f"{BE}/api/auth/login", json={"email": email, "password": pwd}, timeout=30)
    return r.json()["token"]


def H(tok):
    return {"Authorization": f"Bearer {tok}"}


def upload(tok, pdf, email="x@x.com", name="x"):
    with open(os.path.join(PDF_DIR, pdf), "rb") as f:
        return requests.post(f"{BE}/api/candidates/upload-cv", headers=H(tok),
                             files={"file": (pdf, f, "application/pdf")},
                             data={"fullName": name, "email": email}, timeout=300)


phase = sys.argv[1]

if phase == "phase1":
    em = f"cand_err_{RUN}@test.local"
    register(em, "CANDIDATE", "Cand Err")
    tok = login(em)
    t0 = time.time()
    r = upload(tok, "cv_0000.pdf")
    rec("TC-ERR-02", "HTTP 504 + 'Khong ket noi duoc dich vu AI...'",
        f"HTTP {r.status_code} in {time.time()-t0:.1f}s; body={body(r)}",
        "Pass" if r.status_code == 504 else "Fail", "FastAPI process stopped; POST /api/candidates/upload-cv")

elif phase == "phase2":
    # ---------- TC-VAL-04 HR domain validation ----------
    r = register(f"hr_{RUN}@gmail.com", "HR", "HR Gmail", "FPT Software")
    rec("TC-VAL-04", "HTTP 403 + message requiring @fpt.com.vn", f"HTTP {r.status_code}; body={body(r)}",
        "Pass" if r.status_code == 403 and "@fpt.com.vn" in str(body(r)) else "Fail",
        "POST /api/auth/register role=HR company=FPT Software email=@gmail.com")

    # ---------- TC-VAL-05 password length ----------
    r = register(f"short_{RUN}@test.local", "CANDIDATE", "Short Pwd", pwd="12345")
    rec("TC-VAL-05", "Backend HTTP 400 (min=6); frontend shows error",
        f"Backend HTTP {r.status_code}; body={body(r)}",
        "Pass" if r.status_code == 400 else "Fail", "POST /api/auth/register password='12345' (API level only)")

    # ---------- accounts ----------
    hrA = f"hrA_{RUN}@fpt.com.vn"; hrB = f"hrB_{RUN}@vng.com.vn"; cand = f"cand_{RUN}@test.local"
    assert register(hrA, "HR", "HR FPT", "FPT Software").status_code == 200
    assert register(hrB, "HR", "HR VNG", "VNG Corporation").status_code == 200
    assert register(cand, "CANDIDATE", "Candidate Real").status_code == 200
    tA, tB, tC = login(hrA), login(hrB), login(cand)

    # ---------- TC-FNC-03 HR job CRUD (API level) ----------
    job = {"title": f"Java Backend Developer {RUN}", "companyName": "Spoofed Co", "location": "HCM",
           "deadline": "2027-01-31", "description": "Build REST APIs with Java Spring Boot and PostgreSQL",
           "requirements": "Java, Spring Boot, PostgreSQL, Docker, REST API"}
    rc = requests.post(f"{BE}/api/jobs", json=job, headers=H(tA), timeout=30)
    jid = rc.json().get("id") if rc.status_code == 200 else None
    created_company = rc.json().get("companyName") if rc.status_code == 200 else None
    ru = requests.put(f"{BE}/api/jobs/{jid}", json={**job, "title": job["title"] + " (Updated)", "location": "Ha Noi"},
                      headers=H(tA), timeout=30)
    lst = requests.get(f"{BE}/api/jobs/hr/my-company-jobs", headers=H(tA), timeout=30)
    in_list = any(j.get("id") == jid for j in lst.json()) if lst.status_code == 200 else False
    tmp = requests.post(f"{BE}/api/jobs", json={**job, "title": "Temp job to delete"}, headers=H(tA), timeout=30).json()
    rd = requests.delete(f"{BE}/api/jobs/{tmp['id']}", headers=H(tA), timeout=30)
    ok = rc.status_code == 200 and created_company == "FPT Software" and ru.status_code == 200 \
        and ru.json().get("location") == "Ha Noi" and in_list and rd.status_code == 200
    rec("TC-FNC-03", "Create/Update/Delete succeed; companyName forced to HR company",
        f"POST {rc.status_code} (companyName={created_company}); PUT {ru.status_code} (location={ru.json().get('location') if ru.status_code==200 else '-'}); "
        f"listed={in_list}; DELETE {rd.status_code}", "Pass" if ok else "Fail",
        "API level: POST/PUT/DELETE /api/jobs, GET /api/jobs/hr/my-company-jobs (UI not driven by this script)")

    # ---------- TC-ERR-03 PUT non-existing job ----------
    r = requests.put(f"{BE}/api/jobs/999999", json={"title": "Test"}, headers=H(tA), timeout=30)
    rec("TC-ERR-03", "HTTP 404 Not Found (business expectation)", f"HTTP {r.status_code}; body={body(r)}",
        "Pass" if r.status_code == 404 else "Fail", "PUT /api/jobs/999999 with HR token")

    # ---------- TC-FNC-01 multi-CV upload ----------
    r1 = upload(tC, "cv_0001.pdf"); r2 = upload(tC, "cv_0002.pdf")
    apps = requests.get(f"{BE}/api/candidates/my-applications", headers=H(tC), timeout=30)
    ids = [a["id"] for a in apps.json()] if apps.status_code == 200 else []
    ok = r1.status_code == 201 and r2.status_code == 201 and len(ids) == 2 and len(set(ids)) == 2
    rec("TC-FNC-01", "2 independent applications on dashboard",
        f"upload1 HTTP {r1.status_code} (position={body(r1).get('position') if r1.status_code==201 else '-'}); "
        f"upload2 HTTP {r2.status_code} (position={body(r2).get('position') if r2.status_code==201 else '-'}); "
        f"my-applications={[(a['id'], a['position'], a['matchCount'], a['topScore']) for a in apps.json()] if apps.status_code==200 else apps.status_code}",
        "Pass" if ok else "Fail", "POST /api/candidates/upload-cv x2, GET /api/candidates/my-applications")
    cid = ids[0] if ids else None

    # ---------- TC-FNC-02 refresh ----------
    before = requests.get(f"{BE}/api/match/candidate/{cid}", headers=H(tC), timeout=120).json()
    rr = requests.post(f"{BE}/api/match/candidate/{cid}/refresh", headers=H(tC), timeout=300)
    after = rr.json() if rr.status_code == 200 else {}
    srcs = sorted({m.get("source") for m in after.get("content", [])})
    ok = rr.status_code == 200 and len(after.get("content", [])) > 0
    rec("TC-FNC-02", "Refresh returns 200 and re-saves application_matches",
        f"before={len(before.get('content', []))} rows; refresh HTTP {rr.status_code}; after={len(after.get('content', []))} rows; sources={srcs}; "
        f"matchIds changed={[m['matchId'] for m in before.get('content', [])] != [m['matchId'] for m in after.get('content', [])]}",
        "Pass" if ok else "Fail", "API level: POST /api/match/candidate/{id}/refresh (UI toast not verified here)")

    # ---------- TC-FNC-04 HR ranking + preview ----------
    rk = requests.get(f"{BE}/api/match/job/{jid}/ranked", headers=H(tA), timeout=300)
    content = rk.json().get("content", []) if rk.status_code == 200 else []
    scores = [c["score"] for c in content]
    sorted_ok = scores == sorted(scores, reverse=True)
    top = content[0]["candidateId"] if content else None
    pv = requests.get(f"{BE}/api/candidates/{top}?jobPostingId={jid}", headers=H(tA), timeout=30) if top else None
    ok = rk.status_code == 200 and len(content) >= 2 and sorted_ok and pv is not None and pv.status_code == 200 and pv.json().get("cvText")
    rec("TC-FNC-04", "Ranked list sorted desc; preview returns cvText",
        f"ranked HTTP {rk.status_code}; {len(content)} candidates; scores={scores[:5]}; sorted_desc={sorted_ok}; "
        f"preview HTTP {pv.status_code if pv is not None else '-'} cvText_len={len(pv.json().get('cvText','')) if pv is not None and pv.status_code==200 else 0}",
        "Pass" if ok else "Fail", "GET /api/match/job/{id}/ranked, GET /api/candidates/{id}?jobPostingId=")

    # ---------- TC-SEC-01 cross-company IDOR ----------
    p = requests.put(f"{BE}/api/jobs/{jid}", json=job, headers=H(tB), timeout=30)
    d = requests.delete(f"{BE}/api/jobs/{jid}", headers=H(tB), timeout=30)
    g = requests.get(f"{BE}/api/match/job/{jid}/ranked", headers=H(tB), timeout=60)
    v = requests.get(f"{BE}/api/candidates/{cid}?jobPostingId={jid}", headers=H(tB), timeout=30)
    ok = all(x.status_code == 403 for x in (p, d, g, v))
    rec("TC-SEC-01", "HTTP 403 for all cross-company requests",
        f"PUT {p.status_code}; DELETE {d.status_code}; GET ranked {g.status_code}; GET candidate {v.status_code}",
        "Pass" if ok else "Fail", "HR (VNG) token against FPT job/candidate")

    # ---------- TC-SEC-02 identity spoofing / role escalation ----------
    sp = upload(tC, "cv_0003.pdf", email="fake@other.com", name="Fake Name")
    pj = requests.post(f"{BE}/api/jobs", json=job, headers=H(tC), timeout=30)
    ok = sp.status_code == 201 and sp.json().get("email") == cand and sp.json().get("fullName") == "Candidate Real" \
        and pj.status_code == 401
    rec("TC-SEC-02", "Upload stores account email/name; candidate POST /api/jobs -> 401",
        f"upload HTTP {sp.status_code} stored email={sp.json().get('email') if sp.status_code==201 else '-'} fullName={sp.json().get('fullName') if sp.status_code==201 else '-'}; "
        f"POST /api/jobs as CANDIDATE HTTP {pj.status_code}", "Pass" if ok else "Fail",
        "Spoofed form fields email=fake@other.com fullName='Fake Name'")

    # ---------- TC-BND-03 token expiry (only the test account is modified) ----------
    em = f"exp_{RUN}@test.local"; register(em, "CANDIDATE", "Exp User"); tok = login(em)
    pre = requests.get(f"{BE}/api/auth/me", headers=H(tok), timeout=30).status_code
    with psycopg.connect(**DB) as con:
        con.execute("UPDATE accounts SET token_issued_at = now() - interval '24 hours' WHERE email = %s", (em,))
    post = requests.get(f"{BE}/api/auth/me", headers=H(tok), timeout=30).status_code
    with psycopg.connect(**DB) as con:
        con.execute("UPDATE accounts SET token_issued_at = now() - interval '23 hours 50 minutes' WHERE email = %s", (em,))
    edge = requests.get(f"{BE}/api/auth/me", headers=H(tok), timeout=30).status_code
    rec("TC-BND-03", "Fresh token 200; at 24h -> 401; at 23h50m -> 200",
        f"fresh={pre}; issued 24h ago={post}; issued 23h50m ago={edge}",
        "Pass" if (pre, post, edge) == (200, 401, 200) else "Fail",
        "token_issued_at of a dedicated test account updated via SQL; GET /api/auth/me")

    results["_meta"] = {"run_id": RUN, "job_id": jid, "candidate_ids": ids}

elif phase == "bnd03":
    # Re-run of TC-BND-03 with corrected test design.
    # First attempt used DB now() (container = UTC) while the app stores token_issued_at as
    # LocalDateTime in JVM local time (UTC+7) -> the '23h50m' case was really ~30h50m old.
    # Corrected design: shift the stored value relative to itself (timezone-independent).
    em = f"exp2_{RUN}@test.local"; register(em, "CANDIDATE", "Exp User 2"); tok = login(em)
    pre = requests.get(f"{BE}/api/auth/me", headers=H(tok), timeout=30).status_code
    with psycopg.connect(**DB) as con:
        con.execute("UPDATE accounts SET token_issued_at = token_issued_at - interval '23 hours 50 minutes' WHERE email = %s", (em,))
    edge = requests.get(f"{BE}/api/auth/me", headers=H(tok), timeout=30).status_code
    with psycopg.connect(**DB) as con:
        con.execute("UPDATE accounts SET token_issued_at = token_issued_at - interval '10 minutes' WHERE email = %s", (em,))
    post = requests.get(f"{BE}/api/auth/me", headers=H(tok), timeout=30).status_code
    rec("TC-BND-03", "Fresh token 200; issued 23h50m ago -> 200; issued 24h ago -> 401",
        f"fresh={pre}; issued 23h50m ago={edge}; issued 24h00m ago={post}",
        "Pass" if (pre, edge, post) == (200, 200, 401) else "Fail",
        "token_issued_at of a dedicated test account shifted relative to its stored value; GET /api/auth/me. "
        "(Attempt 1 discarded: test-design error, DB now() is UTC while app stores JVM local time)")

json.dump(results, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
