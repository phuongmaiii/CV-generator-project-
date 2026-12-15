# SQL Data Analysis – Index

This folder supersedes the v1.0 draft of this file (which only contained proposed queries and placeholder outputs). All metrics have now been **executed on a real local PostgreSQL database** on 2026-12-15.

| File | Content |
|---|---|
| [Metric_Definitions.md](./Metric_Definitions.md) | Business questions, denominators, matching rules, formulas |
| [Database_Schema.sql](./Database_Schema.sql) | Evaluation schema `eval.*` (separate from application tables) |
| [Dataset_Import_Guide.md](./Dataset_Import_Guide.md) | Reproducible steps: start stack, import, run queries |
| [Data_Validation_Report.md](./Data_Validation_Report.md) | Source files, schema-fit assessment, record counts, integrity checks |
| [SQL_Analysis.sql](./SQL_Analysis.sql) | All analysis queries (A1–A4, B1–B2, C1–C5) |
| [SQL_Results.md](./SQL_Results.md) | Actual results, interpretation, limitations |
| [scripts/import_dataset.py](./scripts/import_dataset.py), [scripts/upload_dataset_via_api.py](./scripts/upload_dataset_via_api.py) | Import scripts |
| [evidence/SQL_Analysis_output_2026-12-15.txt](./evidence/SQL_Analysis_output_2026-12-15.txt) | Raw psql output |

**Headline results (180 synthetic CVs):** production `/parse-cv` overall field-level accuracy 16.67% (email 100%, phone 0%, name/skills/education/experience not extracted); research pipeline 33.98%; position classifier 97.78% exact match (generalisation not verified); HR Correction Rate not calculable (no data); matching coverage 100% but 100% DEMO fallback (TopCV HTTP 429).
