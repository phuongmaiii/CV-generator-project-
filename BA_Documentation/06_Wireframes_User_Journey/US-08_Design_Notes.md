# US-08 Design Notes

| Item | Value |
|---|---|
| Artifact | [US-08_Wireframe.png](./US-08_Wireframe.png) (also [PDF](./US-08_Wireframe.pdf), editable source [US-08_Wireframe.html](./US-08_Wireframe.html)) |
| Status | **Low-fidelity design proposal. Not implemented, not usability-tested.** |
| Tool limitation | No Figma / Claude Design access was available in this environment. The wireframe was built as a static HTML/CSS mock-up and exported to PNG/PDF with headless Chrome. It can be re-drawn in Figma from this reference. |

## 1. Basis in the existing application
| Decision | Reason (existing code/doc) |
|---|---|
| Extend the existing `/candidate-details/:id?jobPostingId=` page instead of a new page | `CandidateDetails.jsx` already shows name, email, industry, position, CV text; access control already uses `jobPostingId` |
| Name and email are read-only | `CandidateController.uploadCv` overwrites them from the logged-in account (BR-CV-02) |
| Industry/Position as dropdowns of model labels | Values come from SVM / rule-based classifiers with fixed label sets (`ai-service/main.py`) |
| Show AI confidence on AI badge | `/parse-cv` returns `industry_confidence`, `position_confidence` (not stored today – would need new columns) |
| Colours / typography | `App.jsx` theme: primary `#23433A`, layout background `#F3F4EF`, Inter font, radius 6 |
| Phone, skills, education, experience marked "MISSING" | Production `/parse-cv` returns no skills/education/experience, and the backend does not store phone (BUG-04). SQL results confirm production extracts only email/phone ([SQL_Results.md](../08_SQL_Data_Analysis/SQL_Results.md)) |

## 2. Key UI rules
1. **AI vs manual indication** – every field carries one badge: `AI` (blue, with confidence), `ĐÃ SỬA` (amber border + badge + original AI value), `THIẾU` (red, nothing extracted), `CHỈ ĐỌC` (grey).
2. **Validation** – client-side + server-side; inline message under the field; *Save* disabled while any error exists or no change was made; counter of unsaved changes in the header and on the Save button.
3. **Save** – one request for all changes; success toast lists the changed fields, editor and time.
4. **Cancel** – confirmation dialog only if there are unsaved changes.
5. **Errors** – 400 inline per field; 401 redirect to login keeping the draft; 403 permission message; 500/timeout banner stating that no data was changed.

## 3. Proposed data/API needs (for backlog EP-06, not implemented)
| Need | Proposal |
|---|---|
| Endpoint | `PUT /api/candidates/{id}?jobPostingId={jobId}` – body: changed fields only; HR ownership check identical to `GET /api/candidates/{id}` |
| Storage | New columns or child tables for skills/education/experience; store `industry_confidence`, `position_confidence`; persist `phone` |
| Audit | Proposed production table `candidate_field_corrections` (matching empty prototype `eval.hr_field_correction` in [Database_Schema.sql](../08_SQL_Data_Analysis/Database_Schema.sql): `candidate_id, hr_account_id, field_name, ai_original_value, hr_corrected_value, corrected_at`) written in the same transaction |
| Metric | Enables HR Correction Rate (Metric B) in [Metric_Definitions.md](../08_SQL_Data_Analysis/Metric_Definitions.md) |

## 4. Validation plan for the design
- Walk through with ≥ 1 HR participant in UAT-S06/S07 ([UAT_Scenarios.md](../07_Testing_UAT/UAT_Scenarios.md)); record feedback in the UAT feedback form.
- Update this wireframe only based on recorded feedback.
