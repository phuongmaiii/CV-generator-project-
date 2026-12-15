-- =====================================================================
-- Database_Schema.sql  -  Evaluation schema for SQL Data Analysis
-- Project : AI Recruitment Assistant (BA portfolio)
-- Target  : PostgreSQL 15 (local docker container cv_postgres_localtest)
--
-- SAFETY
--   * Everything lives in a SEPARATE schema "eval". Application tables in
--     "public" (accounts, candidates, job_postings, match_scores,
--     application_matches) are NOT altered by this script.
--   * Idempotent: CREATE ... IF NOT EXISTS. No DROP of application data.
--   * Re-running the import only replaces rows inside eval.* tables.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS eval;

-- 1) Ground truth: one row per synthetic CV (source: data/synthetic_cvs.json)
CREATE TABLE IF NOT EXISTS eval.cv_ground_truth (
    cv_id        VARCHAR(20) PRIMARY KEY,          -- e.g. cv_0000 (matches PDF file name)
    full_name    TEXT,
    email        TEXT,
    phone        TEXT,
    job_title    TEXT,
    seniority    TEXT,
    skills       JSONB NOT NULL DEFAULT '[]'::jsonb, -- array of strings
    education    JSONB NOT NULL DEFAULT '[]'::jsonb, -- array of {degree, school, graduation_year}
    experience   JSONB NOT NULL DEFAULT '[]'::jsonb, -- array of {company, title, start_date, end_date, description}
    raw          JSONB NOT NULL,
    loaded_at    TIMESTAMP NOT NULL DEFAULT now()
);

-- 2) Extraction results: one row per (CV, extractor)
--    extractor values used in this project:
--      'research_regex_ner'  -> data/nlp_extraction_output/extracted_results.json (offline research pipeline)
--      'production_parse_cv' -> live output of FastAPI POST /parse-cv on data/synthetic_cv_pdfs/*.pdf
CREATE TABLE IF NOT EXISTS eval.cv_extraction_result (
    id           BIGSERIAL PRIMARY KEY,
    cv_id        VARCHAR(20) NOT NULL REFERENCES eval.cv_ground_truth(cv_id),
    extractor    VARCHAR(40) NOT NULL,
    full_name    TEXT,
    email        TEXT,
    phone        TEXT,
    skills       JSONB,          -- NULL = extractor does not produce this field
    job_titles   JSONB,          -- compared with ground-truth experience[].title
    education    JSONB,          -- NULL for both extractors (not produced)
    position_label TEXT,         -- production only (/parse-cv "position")
    industry_label TEXT,         -- production only (/parse-cv "industry")
    raw          JSONB NOT NULL,
    extracted_at TIMESTAMP NOT NULL DEFAULT now(),
    CONSTRAINT uq_extraction UNIQUE (cv_id, extractor)
);

-- 3) HR correction history  (PROPOSED - created empty, no data exists yet)
--    Populated only once a real HR edit feature (US-08) exists and real HR users edit fields.
CREATE TABLE IF NOT EXISTS eval.hr_field_correction (
    id                 BIGSERIAL PRIMARY KEY,
    candidate_id       BIGINT NOT NULL,          -- public.candidates.id
    hr_account_id      BIGINT NOT NULL,          -- public.accounts.id
    field_name         VARCHAR(40) NOT NULL,     -- full_name|email|phone|skills|education|experience|position|industry
    ai_original_value  TEXT,
    hr_corrected_value TEXT,
    corrected_at       TIMESTAMP NOT NULL DEFAULT now()
);

-- 4) Mapping between dataset CVs and application candidates created by uploading
--    the same PDFs through the real API (used for matching coverage on the dataset).
CREATE TABLE IF NOT EXISTS eval.dataset_candidate_map (
    cv_id        VARCHAR(20) PRIMARY KEY REFERENCES eval.cv_ground_truth(cv_id),
    candidate_id BIGINT,                         -- public.candidates.id (NULL if upload failed)
    upload_http_status INT NOT NULL,
    upload_error TEXT,
    uploaded_at  TIMESTAMP NOT NULL DEFAULT now()
);
