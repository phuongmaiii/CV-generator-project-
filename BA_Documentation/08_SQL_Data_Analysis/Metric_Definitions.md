# Metric Definitions

| Item | Value |
|---|---|
| Applies to | [SQL_Analysis.sql](./SQL_Analysis.sql) · results in [SQL_Results.md](./SQL_Results.md) |
| Dataset | 180 synthetic CVs (`cv_0000`–`cv_0179`): ground truth `data/synthetic_cvs.json`, PDFs `data/synthetic_cv_pdfs/` |

## A. CV Extraction Accuracy

**Business question:** How much of the information HR needs is extracted correctly from a CV, per field?

**Extractors compared**
| Extractor id | What it is | Runs in production? |
|---|---|---|
| `production_parse_cv` | Live output of FastAPI `POST /parse-cv` (regex email/phone + SVM position/industry) on each PDF | **Yes** (this is what the app uses) |
| `research_regex_ner` | Pre-computed output of the offline research pipeline (`ai-service/research/nlp_extraction`) stored in `extracted_results.json` | No (research only) |

**Unit of evaluation:** one *field instance* = one field of one CV that has a non-empty ground-truth value.

**Denominator:** per field = number of CVs with non-empty ground truth for that field (180 for all six fields in this dataset). Overall = 6 fields × 180 CVs = **1,080 field instances** per extractor.

**Normalisation & matching rules (strict, per CV)**
| Field | Ground truth | Extracted value compared | Correct when |
|---|---|---|---|
| Name | `full_name` | `full_name` | lower-case, trimmed, collapsed whitespace strings are equal |
| Email | `email` | `email` | lower-case trimmed strings are equal |
| Phone | `phone` | `phone` | digit-only strings are equal (`+`, `.`, `-`, spaces, `x` removed) |
| Skills | `skills[]` | `skills[]` | normalised **sets are equal** (same items, any order) |
| Experience | `experience[].title` | research `job_titles[]` (production: none) | normalised sets are equal |
| Education | `education[]` | none (neither extractor produces education) | — always Missing |

**Status per field instance:** `Missing` = extractor returned null/empty · `Correct` = rule above satisfied · `Incorrect` = a value was returned but the rule failed.

**Formulas**
- Accuracy per field = Correct / evaluated × 100
- Overall field-level accuracy = Σ Correct / Σ evaluated (1,080) × 100
- Missing rate = Missing / evaluated × 100; Error rate = Incorrect / evaluated × 100

**Supplementary item-level metric for list fields (A3):** each extracted item is a true positive if the identical normalised string exists in the ground-truth list. Precision = TP / extracted items; Recall = TP / ground-truth items; F1 = 2TP / (extracted + GT items).
> The research script `evaluate.py` uses **substring** matching, which is more lenient; therefore its `evaluation_report.json` (skills F1 0.8056) is higher than the exact-match F1 reported here.

**Supplementary classifier metric (A4):** `/parse-cv` `position` label vs ground-truth `job_title`, exact case-insensitive match.

## B. HR Correction Rate

**Business question:** How often does HR have to correct AI-extracted fields, and which fields?

- **Definition:** share of AI-extracted field instances that an HR user changed during review.
- **Formula:** Correction rate (field f) = number of reviewed candidates with ≥ 1 correction of f / number of reviewed candidates × 100. Overall = corrected field instances / reviewed field instances × 100.
- **Required data (does not exist):** one row per change: `candidate_id, hr_account_id, field_name, ai_original_value, hr_corrected_value, corrected_at` plus a record that a profile was *reviewed* even when nothing was changed (otherwise the denominator is unknown).
- **Collection method:** implement US-08 edit + audit (backlog EP-06), add a "Mark as reviewed" action, then run query B2 after real HR use. Until then the metric is **not calculable**.

## C. Candidate Matching Coverage

**Business question:** Does every candidate who uploads a CV get matching results, and how good are they?

- **Coverage** = candidates (with non-empty `cv_text`) having ≥ 1 row in `application_matches` or `match_scores` / all such candidates × 100.
- **Source share** = rows per `application_matches.source` (`TOPCV` real crawl vs `DEMO` fallback).
- **Distribution** = best recommendation score per candidate in UI tiers used by `CandidateDashboard.jsx`: High ≥ 80, Medium 50–79, Low < 50.
- **Scope used:** (C1) every candidate in the local test DB; (C2–C5) the 180 dataset CVs uploaded through `POST /api/candidates/upload-cv`, linked via `eval.dataset_candidate_map`.
