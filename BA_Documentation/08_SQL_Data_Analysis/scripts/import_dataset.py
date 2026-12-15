"""
import_dataset.py - Loads the 180 synthetic CVs (ground truth) and two extraction outputs into eval.* tables.

  1. Ground truth        : data/synthetic_cvs.json                              -> eval.cv_ground_truth
  2. Research extractor  : data/nlp_extraction_output/extracted_results.json    -> eval.cv_extraction_result (research_regex_ner)
  3. Production extractor: FastAPI /parse-cv executed in-process (TestClient) on data/synthetic_cv_pdfs/*.pdf
                                                                                  -> eval.cv_extraction_result (production_parse_cv)
DB password is read from env POSTGRES_PASSWORD. Only eval.* tables are written.
Usage:  python import_dataset.py
"""
import json, os, sys, io, contextlib
import psycopg
from psycopg.types.json import Jsonb

ROOT = r"d:\AI Recruitment Assistant\CV-generator-project--main"
DATA = os.path.join(ROOT, "data")
DB = dict(host="localhost", port=5433, dbname="cv_recruitment_db", user="postgres",
          password=os.environ["POSTGRES_PASSWORD"])
SCHEMA_SQL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Database_Schema.sql")

gt = json.load(open(os.path.join(DATA, "synthetic_cvs.json"), encoding="utf-8"))
research = json.load(open(os.path.join(DATA, "nlp_extraction_output", "extracted_results.json"), encoding="utf-8"))

# --- production extractor: run the real FastAPI app in-process -------------------
sys.path.insert(0, os.path.join(ROOT, "ai-service"))
with contextlib.redirect_stderr(io.StringIO()):
    from fastapi.testclient import TestClient
    import main as ai_main
client = TestClient(ai_main.app)
production = {}
for cv in gt:
    pdf = os.path.join(DATA, "synthetic_cv_pdfs", f"{cv['cv_id']}.pdf")
    with open(pdf, "rb") as f:
        r = client.post("/parse-cv", files={"file": (os.path.basename(pdf), f, "application/pdf")})
    production[cv["cv_id"]] = {"http_status": r.status_code, **(r.json() if r.status_code == 200 else {"error": r.text})}

with psycopg.connect(**DB) as con:
    con.execute(open(SCHEMA_SQL, encoding="utf-8").read())
    con.execute("DELETE FROM eval.cv_extraction_result")
    con.execute("DELETE FROM eval.dataset_candidate_map")
    con.execute("DELETE FROM eval.cv_ground_truth")
    for cv in gt:
        con.execute("""INSERT INTO eval.cv_ground_truth
            (cv_id, full_name, email, phone, job_title, seniority, skills, education, experience, raw)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (cv["cv_id"], cv.get("full_name"), cv.get("email"), cv.get("phone"), cv.get("job_title"),
             cv.get("seniority"), Jsonb(cv.get("skills") or []), Jsonb(cv.get("education") or []),
             Jsonb(cv.get("experience") or []), Jsonb(cv)))
    for e in research:
        con.execute("""INSERT INTO eval.cv_extraction_result
            (cv_id, extractor, full_name, email, phone, skills, job_titles, education, raw)
            VALUES (%s,'research_regex_ner',%s,%s,%s,%s,%s,NULL,%s)""",
            (e["cv_id"], e.get("full_name"), e.get("email"), e.get("phone"),
             Jsonb(e.get("skills") or []), Jsonb(e.get("job_titles") or []), Jsonb(e)))
    for cv_id, p in production.items():
        raw = {k: v for k, v in p.items() if k != "text"}
        raw["text_length"] = len(p.get("text") or "")
        con.execute("""INSERT INTO eval.cv_extraction_result
            (cv_id, extractor, full_name, email, phone, skills, job_titles, education, position_label, industry_label, raw)
            VALUES (%s,'production_parse_cv',NULL,%s,%s,NULL,NULL,NULL,%s,%s,%s)""",
            (cv_id, p.get("email"), p.get("phone"), p.get("position"), p.get("industry"), Jsonb(raw)))

print("ground truth rows:", len(gt))
print("research rows:", len(research))
print("production rows:", len(production), "http!=200:", sum(1 for p in production.values() if p["http_status"] != 200))
