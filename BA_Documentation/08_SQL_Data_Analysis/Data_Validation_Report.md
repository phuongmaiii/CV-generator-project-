# Data Validation Report

| Item | Value |
|---|---|
| Validation date | 2026-12-15 |
| Database | Local docker PostgreSQL 15.19 (`cv_postgres_localtest`, port 5433) |
| Evidence | Q0 in [evidence/SQL_Analysis_output_2026-12-15.txt](./evidence/SQL_Analysis_output_2026-12-15.txt); import console output below |

## 1. Source files located

| Source | Path | Records | Identifier |
|---|---|---:|---|
| Ground truth | `data/synthetic_cvs.json` | 180 | `cv_id` (`cv_0000`–`cv_0179`) |
| Research extraction | `data/nlp_extraction_output/extracted_results.json` | 180 | `cv_id` |
| CV PDFs | `data/synthetic_cv_pdfs/*.pdf` | 180 | file name = `cv_id` |
| Research benchmark (reference only) | `data/nlp_extraction_output/evaluation_report.json` | 4 fields | – |

Ground-truth fields: `job_title, seniority, summary, skills[], experience[{company,title,start_date,end_date,description}], education[{degree,school,graduation_year}], full_name, email, phone, cv_id`.
Research fields: `full_name, email, phone, github_usernames, linkedin_usernames, skills[], job_titles[], orgs, dates, cv_id`.

## 2. Schema fit assessment

| Data needed | Existing app schema (`public`) can store? | Decision |
|---|---|---|
| Candidate information | Yes – `candidates` (name, email, phone, skills TEXT, industry, position, cv_text) | Used for matching coverage via real API uploads |
| Extracted CV data (per extractor) | No – one row per upload, no extractor version, no structured lists | New `eval.cv_extraction_result` |
| Ground truth | No | New `eval.cv_ground_truth` |
| HR corrections | No | New `eval.hr_field_correction` (**empty**, proposed) |
| Matching results | Yes – `application_matches`, `match_scores` | Used as-is |
| Link dataset ↔ app candidates | No | New `eval.dataset_candidate_map` |

All new tables are in a separate schema `eval`; see [Database_Schema.sql](./Database_Schema.sql). No `public` table was altered.

## 3. Import results

```
import_dataset.py          -> ground truth rows: 180 | research rows: 180 | production rows: 180  http!=200: 0
upload_dataset_via_api.py  -> uploaded: 180 | http_201: 180 | failed: [] | duration_s: 154.8
```

## 4. Integrity checks (Q0)

| Check | Expected | Actual | Result |
|---|---:|---:|---|
| Ground-truth rows | 180 | 180 | ✅ |
| Research rows | 180 | 180 | ✅ |
| Production `/parse-cv` rows | 180 | 180 | ✅ |
| Production rows with HTTP 200 | 180 | 180 | ✅ |
| GT rows without research row | 0 | 0 | ✅ |
| GT rows missing name/email/phone | – | 0 | ✅ complete |
| GT rows with empty skills / education / experience | – | 0 / 0 / 0 | ✅ complete |
| Unique `cv_id` overlap GT ∩ research | 180 | 180 | ✅ (checked in Python before import) |
| Dataset uploads mapped to `public.candidates` | 180 | 180 | ✅ |

## 5. Data quality observations
- `full_name` is `null` in **all 180** research extractions (the research pipeline does not extract names).
- Ground-truth phones are US-style (e.g. `001-859-282-8819x5219`); production regex targets Vietnamese numbers.
- The local application DB also contains 4 candidates created by system tests (TC-FNC-01, TC-SEC-02, UI test account); C1 includes them, C2–C5 exclude them.
