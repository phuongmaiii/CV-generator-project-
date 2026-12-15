# Test Cases, Execution Results & Bug Reports

| Item | Value |
|---|---|
| Version | 2.0 (updated with real execution of the previously Blocked cases) |
| Execution dates | Round 1: 2026-12-15 ~12:12 (FastAPI only) · Round 2: 2026-12-15 12:30–12:39 (full local stack) |
| Environment (Round 2) | Docker PostgreSQL 15.19 (`cv_postgres_localtest`, port 5433, empty DB, schema by Hibernate `ddl-auto=update`) · Spring Boot 4.1.1-SNAPSHOT jar on Java 23 (`-Duser.timezone=Asia/Ho_Chi_Minh`) · FastAPI (uvicorn, port 8000) · Vite dev server (port 5173) |
| Evidence | **Round 1 (FastAPI):** [evidence/run_ai_tests.py](./evidence/run_ai_tests.py) · [evidence/fastapi_test_results.json](./evidence/fastapi_test_results.json) · **Round 2 (Full stack):** [evidence/run_backend_tests.py](./evidence/run_backend_tests.py) · [evidence/backend_test_results.json](./evidence/backend_test_results.json) · [evidence/reproduce_bug03.py](./evidence/reproduce_bug03.py) · [evidence/bug03_reproduction.json](./evidence/bug03_reproduction.json) |
| UAT | See [UAT_Test_Plan.md](./UAT_Test_Plan.md), [UAT_Scenarios.md](./UAT_Scenarios.md), [UAT_Feedback_Form.md](./UAT_Feedback_Form.md), [UAT_Execution_Report.md](./UAT_Execution_Report.md) – **UAT not yet executed** |

> [!IMPORTANT]
> "Actual Result" values below are copied from real test output. Cases marked **(API level)** were executed against the REST API with a script; the browser UI part of those cases was **not** exercised, because the browser automation could not connect to Chrome (remote debugging not enabled).

## 1. Execution Summary

| Category | Total | Pass | Fail | Blocked |
|---|---:|---:|---:|---:|
| API Testing (FastAPI) | 6 | 5 | 1 | 0 |
| Input Validation | 5 | 5 | 0 | 0 |
| Error Handling | 3 | 2 | 1 | 0 |
| Boundary Testing | 4 | 3 | 1 | 0 |
| Functional Testing (E2E) | 4 | 4 | 0 | 0 |
| UI/UX Testing | 2 | 0 | 0 | 2 |
| Security Testing (safe scope) | 2 | 2 | 0 | 0 |
| **Total** | **26** | **21** | **3** | **2** |

- The 13 previously Blocked cases: **10 Pass, 1 Fail (TC-ERR-03), 2 still Blocked (TC-UI-01, TC-UI-02)**.
- 1 new case added during execution: **TC-BND-04** (end-to-end reproduction of BUG-03) – **Fail**.
- Previous totals (v1.0): 11 Pass / 1 Fail / 13 Blocked of 25.

## 2. Test Cases

| Test Case ID | Feature | Test Scenario | Preconditions | Test Steps | Test Data | Expected Result | Actual Result | Status | Priority |
|---|---|---|---|---|---|---|---|---|---|
| TC-API-01 | `/parse-cv` | Parse valid PDF & classify | FastAPI | POST `/parse-cv` | `cv_0000.pdf` | 200; text, industry, position, email | 200; text_len 1023; INFORMATION-TECHNOLOGY (0.3738); Cybersecurity Analyst (0.4721); email extracted *(Round 1)* | **Pass** | High |
| TC-API-02 | `/parse-cv` phone | Extract international phone | FastAPI | POST `/parse-cv`, read `phone` | `cv_0000.pdf` (`8623011667`) | `phone = 8623011667` | 200 but `phone = null` (regex VN-only) *(Round 1)* | **Fail** | Medium |
| TC-API-03 | `/classify/position` | Classify Backend Developer text | FastAPI | POST JSON | Java/Spring text | label Backend Developer, conf ≥ 0.3 | Backend Developer, 0.364 *(Round 1)* | **Pass** | High |
| TC-API-04 | `/classify/industry` | Rule fallback for meaningless text | FastAPI | POST JSON | `xyz abc 12345` | "Chưa xác định", 0.3 | "Chưa xác định", 0.3 *(Round 1)* | **Pass** | Medium |
| TC-API-05 | `/match-score` | Score related CV/JD | FastAPI | POST JSON | Java CV vs Java JD | 0 < percent ≤ 100 | 0.5602 / 56.02 *(Round 1)* | **Pass** | High |
| TC-API-06 | `/match-topcv` | Crawl or DEMO fallback | FastAPI | POST JSON | keyword Backend Developer | 200 with `source` label | 200; 3 jobs; source DEMO *(Round 1)*. Round 2 root cause: topcv.vn returned **HTTP 429** | **Pass** | High |
| TC-VAL-01 | File type | Reject non-PDF | FastAPI | POST `.txt` | `resume.txt` | 422 "Chỉ chấp nhận file PDF" | 422, same message *(Round 1)* | **Pass** | High |
| TC-VAL-02 | Empty file | Reject 0-byte PDF | FastAPI | POST empty | `empty.pdf` | 422 "File rỗng" | 422 "File rỗng" *(Round 1)* | **Pass** | High |
| TC-VAL-03 | Empty JD | JD empty | FastAPI | POST JSON | JD = "" | 200, score 0 | 200, 0.0 / 0.0 *(Round 1)* | **Pass** | Medium |
| TC-VAL-04 | HR domain | Reject FPT HR with Gmail | Full stack | POST `/api/auth/register` | role HR, FPT Software, `hr_…@gmail.com` | 403 + domain message | **403** `{"message":"Đăng ký từ chối: HR của FPT Software bắt buộc phải sử dụng email đuôi @fpt.com.vn"}` | **Pass** | High |
| TC-VAL-05 | Password length | Password < 6 chars | Full stack | POST `/api/auth/register` | `12345` | Backend 400; frontend error | **Backend 400** (Bad Request). Frontend message not verified **(API level)** | **Pass** | Medium |
| TC-ERR-01 | Corrupt PDF | Fake PDF | FastAPI | POST | `corrupt.pdf` | 422 "Không đọc được nội dung PDF…" | 422, "…No /Root object!…" *(Round 1)* | **Pass** | High |
| TC-ERR-02 | AI service down | Upload while FastAPI stopped | Backend up, FastAPI **stopped** (port 8000 closed) | Candidate login → POST `/api/candidates/upload-cv` | `cv_0000.pdf` | 504 + "Khong ket noi duoc dich vu AI…" | **504 in 0.1 s** `{"error":"Khong ket noi duoc dich vu AI, vui long thu lai sau"}` | **Pass** | High |
| TC-ERR-03 | Unknown job | PUT non-existing job | HR logged in | PUT `/api/jobs/999999` | `{"title":"Test"}` | 404 Not Found | **500 Internal Server Error** (`RuntimeException("Không tìm thấy công việc")`) → BUG-07 | **Fail** | Medium |
| TC-BND-01 | Batch limit | 100 CVs | FastAPI | POST `/match-scores` | 100 items | 200, 100 scores | 200, 100 *(Round 1)* | **Pass** | High |
| TC-BND-02 | Batch overflow | 101 CVs | FastAPI | POST `/match-scores` | 101 items | 422 | 422 "Tối đa 100 CV…" *(Round 1)* | **Pass** | High |
| TC-BND-03 | Token TTL 24 h | Expiry boundary | Dedicated test account | Shift `token_issued_at` by −23h50m, then −24h00m; GET `/api/auth/me` each time | own test account only | fresh 200; 23h50m 200; 24h 401 | **fresh 200; 23h50m 200; 24h00m 401** (see note 1) | **Pass** | High |
| TC-BND-04 *(new)* | HR ranking > 100 CVs | Ranked list when DB holds 184 candidates | 180 dataset CVs uploaded via API + 4 test CVs | HR creates job → GET `/api/match/job/3/ranked` | 184 candidates with `cv_text` | 200 ranked list (business expectation) | **503** in 0.3 s; backend log: `422 … /match-scores: "Tối đa 100 CV cho mỗi lần đối sánh"` → BUG-03 confirmed | **Fail** | High |
| TC-FNC-01 | Multi-CV upload | 2 uploads, no overwrite | Candidate logged in | Upload 2 PDFs → GET `/api/candidates/my-applications` | `cv_0001.pdf`, `cv_0002.pdf` | 2 independent applications | **201, 201**; dashboard: id 2 Data Analyst (3 matches, top 22.82), id 1 Software Architect (3 matches, top 32.15) **(API level)** | **Pass** | High |
| TC-FNC-02 | Refresh matches | Refresh recommendations | Application id 2 exists | GET `/api/match/candidate/2` → POST `/refresh` | – | 200; `application_matches` re-saved | before 3 rows; **refresh 200**; after 3 rows; new matchIds; source DEMO. UI toast not verified **(API level)** | **Pass** | Medium |
| TC-FNC-03 | HR job CRUD | Create, update, delete | HR (FPT) | POST/PUT/DELETE `/api/jobs`, GET `my-company-jobs` | client sent `companyName="Spoofed Co"` | All succeed; company forced to HR company | **POST 200** (companyName = FPT Software); **PUT 200** (location = Ha Noi); listed; **DELETE 200** **(API level)** | **Pass** | High |
| TC-FNC-04 | Ranking & preview | Ranked list + preview | 2 candidates with CV, job id 1 | GET `/api/match/job/1/ranked` → GET `/api/candidates/{top}?jobPostingId=1` | – | sorted desc; cvText returned | **200**; scores [72.3, 6.0] sorted desc; **preview 200**, cvText 1,283 chars **(API level)** | **Pass** | High |
| TC-UI-01 | Role select | Navigate from `/role-select` | Frontend running | Click role cards | – | Login page for selected role | **Not executed** – browser automation could not connect to Chrome (`DevToolsActivePort` missing). Code review still shows `navigate('/login?role=…')` to an undefined route (BUG-01) | **Blocked** | Medium |
| TC-UI-02 | DEMO tag | Show "Dữ liệu minh hoạ" | Candidate `ui.candidate@test.local` with application id 4 (all DEMO) | Login → `/candidate/matches/4` | – | Tag + tooltip shown | **Not executed** (same browser blocker). Prerequisite verified: CORS preflight from `http://localhost:5173` returns 200 with `Access-Control-Allow-Origin: http://localhost:5173` for `/api/candidates/*`, `/api/match/*`, `/api/auth/me`, `/api/jobs/*` | **Blocked** | Low |
| TC-SEC-01 | Cross-company IDOR | HR of VNG vs FPT job/candidate | 2 HR accounts | PUT, DELETE job; GET ranked; GET candidate | VNG token | 403 for all | **PUT 403, DELETE 403, GET ranked 403, GET candidate 403** | **Pass** | Critical |
| TC-SEC-02 | Spoofing / escalation | Fake identity on upload; candidate creates job | Candidate token | Upload with `email=fake@other.com`, `fullName=Fake Name`; POST `/api/jobs` | – | stored account identity; 401 | **201** stored `email=cand_760167@test.local`, `fullName=Candidate Real`; **POST /api/jobs → 401** | **Pass** | Critical |

**Note 1 – TC-BND-03 test-design correction:** the first attempt set `token_issued_at = now() - interval …` using the database clock (UTC), while the application stores `LocalDateTime` in JVM local time (UTC+7). The "23h50m" case was therefore really ~30h50m old and returned 401, a false Fail caused by the test, not by the application. The test was redesigned to shift the stored value relative to itself and re-run; only the corrected run is reported.

**How to unblock TC-UI-01 / TC-UI-02:** open Chrome → `chrome://inspect/#remote-debugging` → enable remote debugging → re-run the two cases with the browser agent (stack must be running), or execute them manually and record screenshots.

## 3. Bug Reports

| ID | Title | Severity | Status | Evidence |
|---|---|---|---|---|
| BUG-01 | `/role-select` navigates to undefined `/login` route | Medium | Open – code review only (UI test Blocked) | `RoleSelect.jsx` L18/L29 vs `App.jsx` routes |
| BUG-02 | HR logout does not clear `AuthContext` user | Medium | Open – code review only | `HRDashboard.jsx` L94–97 |
| BUG-03 | HR ranking fails (503) when > 100 candidates | High | **Confirmed end-to-end** (TC-BND-02, TC-BND-04) | `bug03_reproduction.json`, backend log |
| BUG-04 | Phone not extracted (international) and never stored | Medium | Confirmed (TC-API-02; SQL A1 phone 0/180) | `main.py` L138, `CandidateController.java` L134–144 |
| BUG-05 | FastAPI has no auth; `AiMatchingService` without timeouts | High | **Confirmed at runtime (no-auth FastAPI)**; timeout from code review | `fastapi_test_results.json` (HTTP 200 without auth header), `AiMatchingService.java` L22 |
| BUG-06 | scikit-learn version mismatch warning (1.9.0 → 1.8.0) | Low | Confirmed at runtime | TestClient stderr |
| BUG-07 | `PUT /api/jobs/{id}` returns 500 instead of 404 for unknown id | Medium | **Confirmed** (TC-ERR-03) | see below |
| ENV-01 | Backend cannot start: PostgreSQL rejects JVM timezone `Asia/Saigon` | Medium (environment) | Confirmed; workaround documented | see below |
| OBS-01 | TopCV crawl returns HTTP 429 → 100% DEMO recommendations | Info (external) | Observed 2026-12-15 | SQL C3: 540/540 DEMO |

### BUG-01 – Broken navigation on `/role-select`
`RoleSelect.jsx` calls `navigate('/login?role=candidate')` / `navigate('/login?role=hr')`, but `App.jsx` only defines `/` for `<Auth />`. **Fix:** navigate to `/?role=…` or add a `/login` route. *Runtime confirmation pending (TC-UI-01 Blocked).*

### BUG-02 – HR logout leaves React auth state
`HRDashboard.jsx` logout button runs `localStorage.clear(); navigate('/')` instead of `logout()` from `AuthContext`; `user` stays in memory so `PrivateRoute` may still allow `/hr-dashboard` without reload. **Fix:** call `logout()`.

### BUG-03 – HR ranking returns 503 when the DB holds more than 100 candidates
- **Steps:** (1) upload > 100 CVs (180 dataset PDFs via `upload_dataset_via_api.py`); (2) log in as HR, create a job; (3) `GET /api/match/job/{id}/ranked`.
- **Expected:** ranked list. **Actual:** `503 Service Unavailable` in 0.3 s.
- **Evidence (backend log, 2026-12-15 12:38:51):** `Không thể gọi AI batch cho job id=3: 422 Unprocessable Entity on POST request for "http://localhost:8000/match-scores": "{"detail":"Tối đa 100 CV cho mỗi lần đối sánh"}"`.
- **Cause:** `MatchScoreController.getRankedCandidatesForJob` sends `candidateRepository.findAll()` in one batch; FastAPI limits batches to 100.
- **Fix:** chunk into batches of ≤ 100 and/or pre-filter; add server-side pagination.

### BUG-04 – Phone lost
Regex in `ai-service/main.py` accepts only Vietnamese formats (TC-API-02: `8623011667` → `null`; SQL A1: 0/180). `CandidateController.uploadCv` never calls `setPhone`, so `candidates.phone` is always `NULL`. **Fix:** broaden regex; persist phone.

### BUG-05 – Service-to-service security & timeouts
FastAPI endpoints are public without any key; `AiMatchingService` creates `new RestTemplate()` without the 10 s/120 s timeouts of `RestTemplateConfig`. **Fix:** internal API key header; inject the configured bean.

### BUG-06 – Model/library version mismatch
`.joblib` models were saved with scikit-learn 1.9.0; runtime has 1.8.0 (`InconsistentVersionWarning`). **Fix:** pin the training version in `requirements.txt`.

### BUG-07 – Unknown job id returns 500
- **Steps:** HR token → `PUT /api/jobs/999999` body `{"title":"Test"}`.
- **Expected:** 404. **Actual:** `500 {"error":"Internal Server Error","path":"/api/jobs/999999"}`.
- **Cause:** `orElseThrow(() -> new RuntimeException(...))` in `JobPostingController.updateJob` (same pattern in `deleteJob`, `getById`).
- **Fix:** throw `ResponseStatusException(HttpStatus.NOT_FOUND, …)`.

### ENV-01 – Backend start-up fails on Windows with default JVM timezone
- **Actual:** `FATAL: invalid value for parameter "TimeZone": "Asia/Saigon"` → `Unable to determine Dialect` → context fails.
- **Workaround:** `java -Duser.timezone=Asia/Ho_Chi_Minh -jar …` (documented in [Dataset_Import_Guide.md](../08_SQL_Data_Analysis/Dataset_Import_Guide.md)).

## 4. Test data created (local test DB only)
Test accounts (`@test.local`, `@fpt.com.vn`, `@vng.com.vn` addresses) created by the scripts; 184 candidates (180 dataset + 4 test). No pre-existing user data was used or modified; the only direct SQL update was on the dedicated TC-BND-03 test account.
