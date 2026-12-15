# SQL Results (actual execution)

| Item | Value |
|---|---|
| Execution date | 2026-12-15 (≈12:39 ICT) |
| Database | PostgreSQL 15.19 in docker container `cv_postgres_localtest` (local test DB, not production) |
| Dataset size | 180 ground-truth CVs · 180 research extractions · 180 live `/parse-cv` extractions · 180 PDFs uploaded through the API |
| Query file | [SQL_Analysis.sql](./SQL_Analysis.sql) · Raw psql output: [evidence/SQL_Analysis_output_2026-12-15.txt](./evidence/SQL_Analysis_output_2026-12-15.txt) |
| Definitions | [Metric_Definitions.md](./Metric_Definitions.md) |

## A. CV Extraction Accuracy

### A1 – Per field (strict per-CV rules, n = 180 per field)

| Field | Production `/parse-cv` correct / incorrect / missing | Accuracy | Research pipeline correct / incorrect / missing | Accuracy |
|---|---|---:|---|---:|
| Name | 0 / 0 / 180 | 0.00% | 0 / 0 / 180 | 0.00% |
| Email | 180 / 0 / 0 | **100.00%** | 180 / 0 / 0 | 100.00% |
| Phone | 0 / 0 / 180 | **0.00%** | 180 / 0 / 0 | 100.00% |
| Skills (exact set) | 0 / 0 / 180 | 0.00% | 6 / 174 / 0 | 3.33% |
| Education | 0 / 0 / 180 | 0.00% | 0 / 0 / 180 | 0.00% |
| Experience (job-title set) | 0 / 0 / 180 | 0.00% | 1 / 179 / 0 | 0.56% |

### A2 – Overall field-level accuracy (1,080 field instances each)

| Extractor | Correct | Incorrect | Missing | Overall accuracy |
|---|---:|---:|---:|---:|
| Production `/parse-cv` | 180 | 0 | 900 | **16.67%** |
| Research pipeline | 367 | 353 | 360 | **33.98%** |

### A3 – Item-level P / R / F1 for list fields (exact normalised match)

| Extractor | Field | GT items | Extracted | Matched | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| Research | Skills | 1,430 | 2,011 | 1,270 | 0.6315 | 0.8881 | 0.7382 |
| Research | Experience titles | 312 | 494 | 119 | 0.2409 | 0.3814 | 0.2953 |
| Production | Skills / Experience | 1,430 / 312 | 0 | 0 | – | 0.0000 | 0.0000 |

### A4 – Production position classifier vs ground-truth job title
180 CVs · **176 exact matches (97.78%)** · 4 mismatches, all from the rule-based fallback (confidence = 0.3): `cv_0050`, `cv_0067` (Machine Learning Engineer → "Data / AI Engineer"), `cv_0121` (Data Engineer → "DevOps / Cloud"), `cv_0145` (Data Scientist → "Data / AI Engineer").

**Interpretation**
- The production path reliably extracts **email** only. **Phone = 0%** because the regex only accepts Vietnamese formats (`+84/0084/0…`) while this dataset uses US-style numbers – consistent with TC-API-02 (Fail). Even when found, the backend does not store phone (BUG-04).
- Name, skills, education and experience are **not extracted at all in production**; the research pipeline extracts skills/titles with good recall but low precision and is not integrated.
- Strict per-CV set equality is very demanding (3.33% for skills); the item-level F1 (0.74) is a fairer view of partial usefulness for HR.
- The 97.78% position match is promising **but Not Verified as a generalisation result**: these synthetic CVs may overlap with the SVM training data (training split not documented in the repository).

## B. HR Correction Rate
| Check | Result |
|---|---|
| Rows in `eval.hr_field_correction` | **0** |
| Status | **Not calculable – no HR correction history exists** (US-08 edit feature not implemented; no real HR review sessions yet). No values were invented. |

Data requirements and collection method: see [Metric_Definitions.md §B](./Metric_Definitions.md).

## C. Candidate Matching Coverage

| Metric | All candidates in local DB (C1) | 180 dataset CVs via API (C2) |
|---|---:|---:|
| Total candidates | 184 | 180 (180 uploads HTTP 201, 0 failed) |
| With matching results | 184 | 180 |
| Without matching results | 0 | 0 |
| Coverage | **100.00%** | **100.00%** |

| Source of recommendations (C3) | Rows | Candidates |
|---|---:|---:|
| `TOPCV` (real crawl) | 0 | 0 |
| `DEMO` (fallback) | 540 | 180 |

| Best-score tier (C4) | Candidates | % | Score range |
|---|---:|---:|---|
| High ≥ 80 | 0 | 0% | – |
| Medium 50–79 | 0 | 0% | – |
| Low < 50 | 180 | 100% | 9.76 – 36.53 |

Score statistics (C5, 540 rows): average 22.70, median 22.13, min 9.26, max 36.53, zero-score rows 0.

**Interpretation**
- Coverage is 100%, but **every recommendation is DEMO data**: a direct request to `topcv.vn` from this machine returned **HTTP 429 (Too Many Requests)** on 2026-12-15, so the crawler fell back to 3 generated demo jobs per candidate. Coverage therefore proves the fallback works, not that real job matching works.
- All candidates fall into "Low" because demo job descriptions are one sentence long, so TF-IDF/keyword overlap is low. This is not evidence about matching quality against real JDs.
- With 184 candidates in the DB, the HR ranking endpoint returned **503** (BUG-03 reproduced, FastAPI rejects > 100 CVs) – HR-side coverage is effectively **0%** above 100 candidates.

## Limitations
1. Synthetic, English-only CVs with a single layout family; results do not represent real Vietnamese CVs.
2. Local test DB only; no production data was accessed.
3. Research extraction results are a stored file from an earlier run; they were imported, not re-generated.
4. Matching results depend on external site availability (TopCV 429 at execution time).
