"""
run_ai_tests.py - Reproducible test suite for FastAPI AI Service (ai-service/main.py).
Executes the 12 FastAPI test cases (TC-API-01..06, TC-VAL-01..03, TC-ERR-01, TC-BND-01..02)
plus a runtime check for BUG-05 (unauthenticated access to FastAPI endpoints),
and writes raw UTF-8 JSON evidence to fastapi_test_results.json.

Usage:
    python run_ai_tests.py
"""
import datetime
import io
import json
import os
import sys
import warnings

ROOT = r"d:\AI Recruitment Assistant\CV-generator-project--main"
AI_DIR = os.path.join(ROOT, "ai-service")
PDF_PATH = os.path.join(ROOT, "data", "synthetic_cv_pdfs", "cv_0000.pdf")
OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fastapi_test_results.json")

sys.path.insert(0, AI_DIR)

captured_warnings = []
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    from fastapi.testclient import TestClient
    import main as ai_main
    for item in w:
        captured_warnings.append(f"{item.category.__name__}: {item.message}")

client = TestClient(ai_main.app)
now = lambda: datetime.datetime.now().isoformat(timespec="seconds")

results = {
    "_meta": {
        "executed_at": now(),
        "runner": "fastapi.testclient.TestClient (in-process against ai-service/main.py)",
        "python_version": sys.version.split()[0],
        "sample_pdf": "data/synthetic_cv_pdfs/cv_0000.pdf",
        "startup_warnings_count": len(captured_warnings),
        "startup_warnings_sample": captured_warnings[:3],
    },
    "tests": {},
}

# 1. TC-API-01 & TC-API-02: Valid PDF /parse-cv (fields + international phone check)
with open(PDF_PATH, "rb") as f:
    r = client.post("/parse-cv", files={"file": ("cv_0000.pdf", f, "application/pdf")})
body = r.json()
results["tests"]["TC-API-01"] = {
    "status": "Pass" if (r.status_code == 200 and body.get("text") and body.get("industry") and body.get("position") and body.get("email")) else "Fail",
    "http_status": r.status_code,
    "industry": body.get("industry"),
    "industry_confidence": body.get("industry_confidence"),
    "position": body.get("position"),
    "position_confidence": body.get("position_confidence"),
    "email": body.get("email"),
    "text_len": len(body.get("text") or ""),
    "executed_at": now(),
}
results["tests"]["TC-API-02"] = {
    "status": "Pass" if body.get("phone") == "8623011667" else "Fail",
    "http_status": r.status_code,
    "expected_phone": "8623011667",
    "actual_phone": body.get("phone"),
    "note": "extract_contact_info regex only matches Vietnamese phone prefixes (+84/0084/0)",
    "executed_at": now(),
}

# 2. TC-API-03: /classify/position
r = client.post("/classify/position", json={"cv_text": "Experienced Spring Boot Java Backend Developer building RESTful API microservices"})
b = r.json()
results["tests"]["TC-API-03"] = {
    "status": "Pass" if (r.status_code == 200 and b.get("predicted_label") == "Backend Developer" and b.get("confidence", 0) >= 0.3) else "Fail",
    "http_status": r.status_code,
    "body": b,
    "executed_at": now(),
}

# 3. TC-API-04: /classify/industry fallback on meaningless text
r = client.post("/classify/industry", json={"cv_text": "xyz abc 12345"})
b = r.json()
results["tests"]["TC-API-04"] = {
    "status": "Pass" if (r.status_code == 200 and b.get("predicted_label") == "Chưa xác định" and b.get("confidence") == 0.3) else "Fail",
    "http_status": r.status_code,
    "body": b,
    "executed_at": now(),
}

# 4. TC-API-05: /match-score valid
r = client.post("/match-score", json={
    "cv_text": "Java Spring Boot PostgreSQL REST API Docker",
    "job_description": "Hiring Backend Developer with Java Spring Boot PostgreSQL",
})
b = r.json()
results["tests"]["TC-API-05"] = {
    "status": "Pass" if (r.status_code == 200 and 0 < b.get("match_percent", 0) <= 100) else "Fail",
    "http_status": r.status_code,
    "body": b,
    "executed_at": now(),
}

# 5. TC-API-06: /match-topcv crawl or DEMO fallback
r = client.post("/match-topcv", json={"keyword": "Backend Developer", "cv_text": "Java Spring Boot SQL", "candidate_id": "1"})
b = r.json()
content = b.get("content", [])
results["tests"]["TC-API-06"] = {
    "status": "Pass" if (r.status_code == 200 and len(content) > 0 and content[0].get("source") in ("TOPCV", "DEMO")) else "Fail",
    "http_status": r.status_code,
    "count": len(content),
    "sources": sorted({c.get("source") for c in content}),
    "first_item": content[0] if content else None,
    "executed_at": now(),
}

# 6. TC-VAL-01: Non-PDF file
r = client.post("/parse-cv", files={"file": ("resume.txt", b"Hello CV", "text/plain")})
results["tests"]["TC-VAL-01"] = {
    "status": "Pass" if r.status_code == 422 else "Fail",
    "http_status": r.status_code,
    "body": r.json(),
    "executed_at": now(),
}

# 7. TC-VAL-02: Empty PDF file
r = client.post("/parse-cv", files={"file": ("empty.pdf", b"", "application/pdf")})
results["tests"]["TC-VAL-02"] = {
    "status": "Pass" if r.status_code == 422 else "Fail",
    "http_status": r.status_code,
    "body": r.json(),
    "executed_at": now(),
}

# 8. TC-VAL-03: Empty JD
r = client.post("/match-score", json={"cv_text": "Java Spring Boot", "job_description": ""})
b = r.json()
results["tests"]["TC-VAL-03"] = {
    "status": "Pass" if (r.status_code == 200 and b.get("match_score") == 0.0 and b.get("match_percent") == 0.0) else "Fail",
    "http_status": r.status_code,
    "body": b,
    "executed_at": now(),
}

# 9. TC-ERR-01: Corrupted PDF
r = client.post("/parse-cv", files={"file": ("corrupt.pdf", b"not a real pdf binary", "application/pdf")})
results["tests"]["TC-ERR-01"] = {
    "status": "Pass" if r.status_code == 422 else "Fail",
    "http_status": r.status_code,
    "body": r.json(),
    "executed_at": now(),
}

# 10. TC-BND-01 & TC-BND-02: Batch limit 100 vs 101
cands_100 = [{"candidate_id": i, "cv_text": "Java Spring Boot SQL"} for i in range(1, 101)]
r100 = client.post("/match-scores", json={"job_description": "Java Spring Boot", "candidates": cands_100})
results["tests"]["TC-BND-01"] = {
    "status": "Pass" if (r100.status_code == 200 and len(r100.json().get("scores", [])) == 100) else "Fail",
    "http_status": r100.status_code,
    "scores_count": len(r100.json().get("scores", [])),
    "executed_at": now(),
}
cands_101 = [{"candidate_id": i, "cv_text": "Java Spring Boot SQL"} for i in range(1, 102)]
r101 = client.post("/match-scores", json={"job_description": "Java Spring Boot", "candidates": cands_101})
results["tests"]["TC-BND-02"] = {
    "status": "Pass" if r101.status_code == 422 else "Fail",
    "http_status": r101.status_code,
    "body": r101.json(),
    "executed_at": now(),
}

# 11. BUG-05 runtime verification: unauthenticated access to FastAPI endpoints
r_noauth = client.post("/match-score", json={"cv_text": "Python SQL", "job_description": "Python SQL"}, headers={})
results["bug_verifications"] = {
    "BUG-05_no_auth_fastapi": {
        "confirmed": r_noauth.status_code == 200,
        "http_status_without_auth_header": r_noauth.status_code,
        "body": r_noauth.json(),
        "note": "FastAPI accepts requests with zero authentication/API-key headers",
        "executed_at": now(),
    },
    "BUG-06_sklearn_warning": {
        "confirmed": any("InconsistentVersionWarning" in msg for msg in captured_warnings),
        "warnings_count": len(captured_warnings),
    },
}

with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as out:
    json.dump(results, out, ensure_ascii=False, indent=2)

passed = sum(1 for v in results["tests"].values() if v["status"] == "Pass")
failed = sum(1 for v in results["tests"].values() if v["status"] == "Fail")
print(f"Saved {OUT_PATH} | Pass={passed}, Fail={failed}, BUG-05 confirmed={results['bug_verifications']['BUG-05_no_auth_fastapi']['confirmed']}, BUG-06 confirmed={results['bug_verifications']['BUG-06_sklearn_warning']['confirmed']}")
