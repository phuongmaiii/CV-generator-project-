# AI Usage & Validation Log

| Item | Value |
|---|---|
| Author | [My Name] – Personal Portfolio Project |
| Last updated | 2026-12-15 |
| Scope | BA documentation, testing, SQL analysis and source-code analysis of the AI Recruitment Assistant |

## 1. AI tools used

| Tool | Used for | Confirmed? |
|---|---|---|
| **Antigravity** (AI coding agent) | Code analysis, drafting BA documents, writing test/import scripts, running tests and SQL locally, wireframe mock-up | Yes – all files in `BA_Documentation/` were produced in Antigravity sessions on 2026-12-15 |
| ChatGPT | *[Project owner to confirm or delete]* | Not confirmed |
| Cursor | *[Project owner to confirm or delete]* | Not confirmed |

## 2. Activities supported by AI
Requirement drafting (BRD/FRD) · User stories & Given/When/Then criteria · Test case design and Python test scripts · SQL schema, import scripts and analysis queries · Process/sequence diagrams (Mermaid) · Source-code reading to extract endpoints, rules and validations · US-08 wireframe (HTML → PNG/PDF).

## 3. How AI output was verified

| Output | Verification method |
|---|---|
| Requirements & business rules | Every rule traced to a file/line in `backend-service`, `ai-service`, `frontend` (e.g. 24 h TTL → `AuthUtil.TOKEN_TTL_HOURS`; domain check → `AuthController`); features without code evidence labelled *Proposed* / *Not Verified* |
| API documentation | Endpoint count compared with source: 20 Spring mappings + 6 FastAPI routes = 26 operations; `openapi.yaml` validated by parsing (23 paths / 26 operations) |
| Test cases | Executed against the running stack; actual HTTP status and bodies stored in `07_Testing_UAT/evidence/backend_test_results.json` |
| SQL | Run on PostgreSQL 15.19 with `ON_ERROR_STOP=1`; table/column names taken from JPA entities and Hibernate-generated schema (`\dt`); raw output saved in `08_SQL_Data_Analysis/evidence/` |
| Metrics | Cross-checked: SQL A1 phone 0/180 agrees with independent test TC-API-02 (Fail); research F1 difference explained by matching rule (exact vs substring in `evaluate.py`) |

## 4. AI limitations actually encountered (and corrected)

| # | What happened | How it was detected | Correction |
|---|---|---|---|
| 1 | **Wrong suspicion about CORS** – earlier architecture notes suggested `@CrossOrigin` on `CandidateController` (Vercel only) might break local development | CORS preflight from `http://localhost:5173` returned 200 with correct `Access-Control-Allow-Origin` (global `CorsConfig` is merged) | Recorded the actual behaviour in TC-UI-02; the inconsistency remains a maintainability note, not a bug |
| 2 | **Flawed test design (TC-BND-03)** – AI-written SQL used the DB clock (UTC) while the app stores JVM local time (UTC+7), producing a false Fail | Result contradicted code logic in `AuthUtil`; timezone checked (`SHOW timezone` = Etc/UTC) | Test redesigned to shift the stored value relative to itself; false result discarded and documented |
| 3 | **Incomplete OpenAPI spec** – first version listed 17 paths / 20 operations, missing 6 real operations (`/classify/*`, `/match-score`, `POST /api/match/{c}/{j}`, `GET /api/match/job/{id}`, `GET /api/jobs/hr/{hrId}/my-jobs`) | Automated count of mappings in source vs parsed YAML | Added the 6 operations |
| 4 | **Unintended side effect of a Docker command** – the compose override recreated a stopped legacy container (`cv_postgres`) under a new name | Compose output "Container cv_postgres Recreate" | Verified the original data volume still exists and is untouched; documented the restore command |
| 5 | **Placeholder metrics** – v1.0 SQL document only contained proposed queries with placeholder outputs | Review against the "no fabricated results" rule | Replaced by executed queries with real results and limitations |
| 6 | **Tool-environment gaps** – AI could not drive the browser (Chrome remote debugging off) and had no Figma access | Tool errors | UI tests marked *Blocked*; wireframe produced as HTML/PNG with the limitation stated |

## 5. Final responsibility
- All AI output was reviewed against source code, runtime behaviour or database output before being kept.
- No test result, UAT feedback, interview finding, sprint record or metric was invented; pending activities are labelled *Pending/Blocked/Planned*.
- Final decisions on scope, priorities and wording are made by the project owner, who is accountable for the content.

## 6. Owner reproducibility & pre-submission checklist
Before submitting this portfolio or presenting it in an interview, the project owner should personally re-run and verify:
1. **Replace `[My Name]`** in 4 files: `README.md`, `01_BRD/BRD_AI_Recruitment_Assistant.md`, `07_Testing_UAT/UAT_Test_Plan.md`, `11_AI_Usage_Log/AI_Usage_and_Validation_Log.md` (and confirm/delete ChatGPT & Cursor in §1 above).
2. **Re-run FastAPI tests (12 cases + BUG-05/06):** `python BA_Documentation/07_Testing_UAT/evidence/run_ai_tests.py` → outputs `fastapi_test_results.json`.
3. **Re-run Backend tests & SQL analysis:** follow `08_SQL_Data_Analysis/Dataset_Import_Guide.md` (§2–§4) to reproduce the 21 Pass / 3 Fail test counts and all SQL metrics in `SQL_Results.md`.
4. **Always cite metrics with context:** state that 100% matching coverage used 100% DEMO fallback (TopCV HTTP 429) and that the 97.78% position classifier match on synthetic CVs has unverified generalisation.
