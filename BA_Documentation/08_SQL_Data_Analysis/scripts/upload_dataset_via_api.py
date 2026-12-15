"""
upload_dataset_via_api.py - Uploads the 180 synthetic CV PDFs through the REAL application API
(POST /api/candidates/upload-cv) using one dedicated test candidate account, then records the
resulting candidate ids in eval.dataset_candidate_map. This exercises the production path
React-equivalent -> Spring Boot -> FastAPI /parse-cv -> PostgreSQL -> FastAPI /match-topcv -> application_matches.
Only LOCAL test database is used. Usage: python upload_dataset_via_api.py
"""
import os, json, time, uuid
import requests, psycopg

BE = "http://localhost:8080"
PDF_DIR = r"d:\AI Recruitment Assistant\CV-generator-project--main\data\synthetic_cv_pdfs"
DB = dict(host="localhost", port=5433, dbname="cv_recruitment_db", user="postgres",
          password=os.environ["POSTGRES_PASSWORD"])

email = f"dataset.loader.{uuid.uuid4().hex[:6]}@test.local"
pwd = "Ds" + uuid.uuid4().hex[:10]
requests.post(f"{BE}/api/auth/register", json={"email": email, "password": pwd, "fullName": "Dataset Loader",
                                                "role": "CANDIDATE"}, timeout=30).raise_for_status()
token = requests.post(f"{BE}/api/auth/login", json={"email": email, "password": pwd}, timeout=30).json()["token"]

t0 = time.time()
rows = []
for name in sorted(os.listdir(PDF_DIR)):
    cv_id = name[:-4]
    with open(os.path.join(PDF_DIR, name), "rb") as f:
        try:
            r = requests.post(f"{BE}/api/candidates/upload-cv", headers={"Authorization": f"Bearer {token}"},
                              files={"file": (name, f, "application/pdf")},
                              data={"fullName": "x", "email": "x@x.com"}, timeout=300)
            cid = r.json().get("id") if r.status_code == 201 else None
            err = None if r.status_code == 201 else r.text[:300]
            status = r.status_code
        except Exception as e:
            cid, status, err = None, 0, str(e)[:300]
    rows.append((cv_id, cid, status, err))

with psycopg.connect(**DB) as con:
    con.execute("DELETE FROM eval.dataset_candidate_map")
    for row in rows:
        con.execute("INSERT INTO eval.dataset_candidate_map (cv_id, candidate_id, upload_http_status, upload_error) "
                    "VALUES (%s,%s,%s,%s)", row)

print(json.dumps({"account": email, "uploaded": len(rows), "http_201": sum(1 for r in rows if r[2] == 201),
                  "failed": [r for r in rows if r[2] != 201][:5], "duration_s": round(time.time() - t0, 1)}, indent=2))
