-- =====================================================================
-- SQL_Analysis.sql  -  AI Recruitment Assistant: data-quality metrics
-- Run:  docker exec -i cv_postgres_localtest psql -U postgres -d cv_recruitment_db -f - < SQL_Analysis.sql
-- Schemas: eval.* (dataset, see Database_Schema.sql) and public.* (application tables)
-- Definitions & matching rules: Metric_Definitions.md
-- =====================================================================
\pset footer off

-- Helper view: one row per (cv, extractor, field) with a status Correct / Incorrect / Missing
CREATE OR REPLACE VIEW eval.v_field_status AS
WITH base AS (
    SELECT g.cv_id, e.extractor,
           g.full_name AS gt_name, e.full_name AS ex_name,
           g.email AS gt_email, e.email AS ex_email,
           g.phone AS gt_phone, e.phone AS ex_phone,
           g.skills AS gt_skills, e.skills AS ex_skills,
           (SELECT COALESCE(jsonb_agg(x->>'title'), '[]'::jsonb) FROM jsonb_array_elements(g.experience) x) AS gt_exp,
           e.job_titles AS ex_exp,
           g.education AS gt_edu, e.education AS ex_edu
    FROM eval.cv_ground_truth g
    JOIN eval.cv_extraction_result e ON e.cv_id = g.cv_id
),
norm AS (
    SELECT cv_id, extractor,
        lower(btrim(regexp_replace(gt_name, '\s+', ' ', 'g')))  AS gt_name,
        NULLIF(lower(btrim(regexp_replace(ex_name, '\s+', ' ', 'g'))), '') AS ex_name,
        lower(btrim(gt_email)) AS gt_email, NULLIF(lower(btrim(ex_email)), '') AS ex_email,
        regexp_replace(gt_phone, '\D', '', 'g') AS gt_phone,
        NULLIF(regexp_replace(COALESCE(ex_phone, ''), '\D', '', 'g'), '') AS ex_phone,
        (SELECT array_agg(DISTINCT lower(btrim(v))) FROM jsonb_array_elements_text(gt_skills) v) AS gt_skills,
        CASE WHEN ex_skills IS NULL OR jsonb_array_length(ex_skills) = 0 THEN NULL
             ELSE (SELECT array_agg(DISTINCT lower(btrim(v))) FROM jsonb_array_elements_text(ex_skills) v) END AS ex_skills,
        (SELECT array_agg(DISTINCT lower(btrim(v))) FROM jsonb_array_elements_text(gt_exp) v) AS gt_exp,
        CASE WHEN ex_exp IS NULL OR jsonb_array_length(ex_exp) = 0 THEN NULL
             ELSE (SELECT array_agg(DISTINCT lower(btrim(v))) FROM jsonb_array_elements_text(ex_exp) v) END AS ex_exp,
        jsonb_array_length(gt_edu) AS gt_edu_n,
        CASE WHEN ex_edu IS NULL OR jsonb_array_length(ex_edu) = 0 THEN NULL ELSE ex_edu END AS ex_edu
    FROM base
)
SELECT cv_id, extractor, 'name' AS field,
       CASE WHEN gt_name IS NULL THEN 'No GT' WHEN ex_name IS NULL THEN 'Missing'
            WHEN ex_name = gt_name THEN 'Correct' ELSE 'Incorrect' END AS status FROM norm
UNION ALL
SELECT cv_id, extractor, 'email',
       CASE WHEN gt_email IS NULL THEN 'No GT' WHEN ex_email IS NULL THEN 'Missing'
            WHEN ex_email = gt_email THEN 'Correct' ELSE 'Incorrect' END FROM norm
UNION ALL
SELECT cv_id, extractor, 'phone',
       CASE WHEN gt_phone IS NULL OR gt_phone = '' THEN 'No GT' WHEN ex_phone IS NULL THEN 'Missing'
            WHEN ex_phone = gt_phone THEN 'Correct' ELSE 'Incorrect' END FROM norm
UNION ALL
SELECT cv_id, extractor, 'skills',
       CASE WHEN gt_skills IS NULL THEN 'No GT' WHEN ex_skills IS NULL THEN 'Missing'
            WHEN ex_skills @> gt_skills AND gt_skills @> ex_skills THEN 'Correct' ELSE 'Incorrect' END FROM norm
UNION ALL
SELECT cv_id, extractor, 'experience',
       CASE WHEN gt_exp IS NULL THEN 'No GT' WHEN ex_exp IS NULL THEN 'Missing'
            WHEN ex_exp @> gt_exp AND gt_exp @> ex_exp THEN 'Correct' ELSE 'Incorrect' END FROM norm
UNION ALL
SELECT cv_id, extractor, 'education',
       CASE WHEN gt_edu_n = 0 THEN 'No GT' WHEN ex_edu IS NULL THEN 'Missing' ELSE 'Incorrect' END FROM norm;

-- Helper view: item-level matches for list fields (skills, experience titles)
CREATE OR REPLACE VIEW eval.v_list_items AS
WITH lists AS (
    SELECT g.cv_id, e.extractor, 'skills' AS field,
           ARRAY(SELECT DISTINCT lower(btrim(v)) FROM jsonb_array_elements_text(g.skills) v) AS gt,
           ARRAY(SELECT DISTINCT lower(btrim(v)) FROM jsonb_array_elements_text(COALESCE(e.skills, '[]'::jsonb)) v) AS ex
    FROM eval.cv_ground_truth g JOIN eval.cv_extraction_result e ON e.cv_id = g.cv_id
    UNION ALL
    SELECT g.cv_id, e.extractor, 'experience',
           ARRAY(SELECT DISTINCT lower(btrim(x->>'title')) FROM jsonb_array_elements(g.experience) x),
           ARRAY(SELECT DISTINCT lower(btrim(v)) FROM jsonb_array_elements_text(COALESCE(e.job_titles, '[]'::jsonb)) v)
    FROM eval.cv_ground_truth g JOIN eval.cv_extraction_result e ON e.cv_id = g.cv_id
)
SELECT cv_id, extractor, field,
       cardinality(gt) AS gt_items, cardinality(ex) AS ex_items,
       (SELECT count(*) FROM unnest(ex) i WHERE i = ANY(gt)) AS tp
FROM lists;

\echo '=== Q0. Dataset size & integrity ==='
SELECT (SELECT count(*) FROM eval.cv_ground_truth) AS gt_rows,
       (SELECT count(*) FROM eval.cv_extraction_result WHERE extractor = 'research_regex_ner') AS research_rows,
       (SELECT count(*) FROM eval.cv_extraction_result WHERE extractor = 'production_parse_cv') AS production_rows,
       (SELECT count(*) FROM eval.cv_extraction_result WHERE extractor = 'production_parse_cv' AND (raw->>'http_status')::int = 200) AS production_http_200,
       (SELECT count(*) FROM eval.cv_ground_truth g WHERE NOT EXISTS
            (SELECT 1 FROM eval.cv_extraction_result e WHERE e.cv_id = g.cv_id AND e.extractor = 'research_regex_ner')) AS gt_without_research,
       (SELECT count(*) FROM eval.cv_ground_truth WHERE full_name IS NULL OR email IS NULL OR phone IS NULL) AS gt_missing_scalar,
       (SELECT count(*) FROM eval.cv_ground_truth WHERE jsonb_array_length(skills) = 0) AS gt_empty_skills,
       (SELECT count(*) FROM eval.cv_ground_truth WHERE jsonb_array_length(education) = 0) AS gt_empty_education,
       (SELECT count(*) FROM eval.cv_ground_truth WHERE jsonb_array_length(experience) = 0) AS gt_empty_experience;

\echo '=== A1. CV Extraction Accuracy per field (strict, per-CV) ==='
SELECT extractor, field,
       count(*) FILTER (WHERE status <> 'No GT') AS evaluated,
       count(*) FILTER (WHERE status = 'Correct')   AS correct,
       count(*) FILTER (WHERE status = 'Incorrect') AS incorrect,
       count(*) FILTER (WHERE status = 'Missing')   AS missing,
       round(100.0 * count(*) FILTER (WHERE status = 'Correct') / NULLIF(count(*) FILTER (WHERE status <> 'No GT'), 0), 2) AS accuracy_pct
FROM eval.v_field_status
GROUP BY extractor, field
ORDER BY extractor, array_position(ARRAY['name','email','phone','skills','education','experience'], field);

\echo '=== A2. Overall field-level accuracy (6 fields x evaluated CVs) ==='
SELECT extractor,
       count(*) FILTER (WHERE status <> 'No GT') AS field_instances,
       count(*) FILTER (WHERE status = 'Correct')   AS correct,
       count(*) FILTER (WHERE status = 'Incorrect') AS incorrect,
       count(*) FILTER (WHERE status = 'Missing')   AS missing,
       round(100.0 * count(*) FILTER (WHERE status = 'Correct') / NULLIF(count(*) FILTER (WHERE status <> 'No GT'), 0), 2) AS overall_accuracy_pct
FROM eval.v_field_status GROUP BY extractor ORDER BY extractor;

\echo '=== A3. Item-level precision / recall / F1 for list fields (exact normalised item match) ==='
SELECT extractor, field,
       sum(gt_items) AS gt_items, sum(ex_items) AS extracted_items, sum(tp) AS matched_items,
       round(sum(tp)::numeric / NULLIF(sum(ex_items), 0), 4) AS precision,
       round(sum(tp)::numeric / NULLIF(sum(gt_items), 0), 4) AS recall,
       round(2 * sum(tp)::numeric / NULLIF(sum(ex_items) + sum(gt_items), 0), 4) AS f1
FROM eval.v_list_items GROUP BY extractor, field ORDER BY extractor, field;

\echo '=== A4. Production classifier: predicted position vs ground-truth job_title (exact, case-insensitive) ==='
SELECT count(*) AS cvs,
       count(*) FILTER (WHERE lower(e.position_label) = lower(g.job_title)) AS exact_match,
       round(100.0 * count(*) FILTER (WHERE lower(e.position_label) = lower(g.job_title)) / count(*), 2) AS exact_match_pct,
       count(*) FILTER (WHERE (e.raw->>'position_confidence')::numeric <= 0.3) AS rule_fallback_or_low_conf,
       count(*) FILTER (WHERE e.position_label = 'Chưa xác định') AS undetermined
FROM eval.cv_extraction_result e JOIN eval.cv_ground_truth g USING (cv_id)
WHERE e.extractor = 'production_parse_cv';

\echo '=== B1. HR Correction Rate - data availability check ==='
SELECT (SELECT count(*) FROM eval.hr_field_correction) AS hr_correction_rows,
       CASE WHEN (SELECT count(*) FROM eval.hr_field_correction) = 0
            THEN 'NO DATA - metric cannot be calculated (edit feature US-08 not implemented)'
            ELSE 'data available' END AS status;

\echo '=== B2. HR Correction Rate by field (returns rows only when real correction data exists) ==='
WITH reviewed AS (SELECT count(DISTINCT candidate_id) AS n FROM eval.hr_field_correction)
SELECT field_name, count(*) AS corrections, count(DISTINCT candidate_id) AS candidates_affected,
       round(100.0 * count(DISTINCT candidate_id) / NULLIF((SELECT n FROM reviewed), 0), 2) AS pct_of_reviewed_candidates
FROM eval.hr_field_correction
WHERE COALESCE(ai_original_value, '') IS DISTINCT FROM COALESCE(hr_corrected_value, '')
GROUP BY field_name ORDER BY corrections DESC;

\echo '=== C1. Matching coverage - all candidates in local application DB ==='
WITH c AS (
    SELECT cd.id,
           EXISTS (SELECT 1 FROM public.application_matches am WHERE am.candidate_id = cd.id) AS has_app_match,
           EXISTS (SELECT 1 FROM public.match_scores ms WHERE ms.candidate_id = cd.id)       AS has_pair_score
    FROM public.candidates cd WHERE cd.cv_text IS NOT NULL AND btrim(cd.cv_text) <> ''
)
SELECT count(*) AS total_candidates,
       count(*) FILTER (WHERE has_app_match OR has_pair_score) AS with_matching,
       count(*) FILTER (WHERE NOT (has_app_match OR has_pair_score)) AS without_matching,
       round(100.0 * count(*) FILTER (WHERE has_app_match OR has_pair_score) / NULLIF(count(*), 0), 2) AS coverage_pct
FROM c;

\echo '=== C2. Matching coverage - the 180 dataset CVs uploaded through POST /api/candidates/upload-cv ==='
SELECT count(*) AS dataset_cvs,
       count(*) FILTER (WHERE m.upload_http_status = 201) AS uploaded_ok,
       count(*) FILTER (WHERE m.upload_http_status <> 201) AS upload_failed,
       count(*) FILTER (WHERE EXISTS (SELECT 1 FROM public.application_matches am WHERE am.candidate_id = m.candidate_id)) AS with_matching,
       round(100.0 * count(*) FILTER (WHERE EXISTS (SELECT 1 FROM public.application_matches am WHERE am.candidate_id = m.candidate_id))
             / NULLIF(count(*), 0), 2) AS coverage_pct_of_dataset
FROM eval.dataset_candidate_map m;

\echo '=== C3. Source of saved recommendations (TOPCV real crawl vs DEMO fallback) - dataset candidates ==='
SELECT am.source, count(*) AS match_rows, count(DISTINCT am.candidate_id) AS candidates
FROM public.application_matches am JOIN eval.dataset_candidate_map m ON m.candidate_id = am.candidate_id
GROUP BY am.source ORDER BY am.source;

\echo '=== C4. Distribution of best recommendation score per dataset candidate (UI tiers) ==='
WITH best AS (
    SELECT m.cv_id, max(am.score) AS best_score
    FROM eval.dataset_candidate_map m LEFT JOIN public.application_matches am ON am.candidate_id = m.candidate_id
    GROUP BY m.cv_id
)
SELECT CASE WHEN best_score IS NULL THEN '4. No result'
            WHEN best_score >= 80 THEN '1. High (>=80)'
            WHEN best_score >= 50 THEN '2. Medium (50-79)'
            ELSE '3. Low (<50)' END AS tier,
       count(*) AS candidates, round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS pct,
       round(min(best_score)::numeric, 2) AS min_score, round(max(best_score)::numeric, 2) AS max_score
FROM best GROUP BY 1 ORDER BY 1;

\echo '=== C5. Score statistics of saved recommendations (dataset candidates) ==='
SELECT count(*) AS rows, round(avg(am.score)::numeric, 2) AS avg_score,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY am.score))::numeric, 2) AS median_score,
       round(min(am.score)::numeric, 2) AS min_score, round(max(am.score)::numeric, 2) AS max_score,
       count(*) FILTER (WHERE am.score = 0) AS zero_score_rows
FROM public.application_matches am JOIN eval.dataset_candidate_map m ON m.candidate_id = am.candidate_id;
