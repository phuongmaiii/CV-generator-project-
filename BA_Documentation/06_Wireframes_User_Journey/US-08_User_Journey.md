# US-08 User Journey – HR reviews and edits AI-extracted CV information

| Item | Value |
|---|---|
| User story | US-08 in [FRD_and_User_Stories.md](../02_FRD_User_Stories/FRD_and_User_Stories.md) – *"As an HR / Recruiter, I want to review and edit candidate fields extracted by AI (phone, skills, industry, position) with change tracking…"* |
| Implementation status | **Proposed – not implemented.** Today `/candidate-details/:id` (CandidateDetails.jsx) is read-only and there is no `PUT /api/candidates/{id}`. |
| Related | [US-08_Wireframe.png](./US-08_Wireframe.png) · [US-08_Wireframe.pdf](./US-08_Wireframe.pdf) · [US-08_Design_Notes.md](./US-08_Design_Notes.md) |

## 1. Analysis of US-08 (from existing AC-08.1 – AC-08.3)

| Aspect | Derived from |
|---|---|
| **User goal** | Correct wrong/missing AI-extracted data so screening is based on accurate data, and leave an audit trail (AC-08.1) |
| **User actions** | Open candidate → compare fields with CV text → edit → save or cancel |
| **Fields** | Editable: phone, skills, industry, position (named in US-08); education, experience (needed for HR Correction Rate metric, currently not stored). Read-only: full name, email (backend overwrites them from the account – BR-CV-02) |
| **Validation** | Phone format; required fields not blank (AC-08.2) → `400` with per-field errors, no overwrite |
| **Error states** | Validation error (400), not authorised (401/403 – existing ownership rule BR-HR-03), DB failure → full rollback, `500` (AC-08.3) |
| **Save behaviour** | Update `candidates` + insert old/new values in an audit table in **one transaction** (AC-08.1, AC-08.3) |

## 2. Journey (happy path + alternatives)

```mermaid
flowchart TD
    S([HR on ranked list /hr-matches/:jobId]) --> A["1. Click 'Preview CV' -> candidate profile opens"]
    A --> P{"Has access to this job's company? (existing rule)"}
    P -- No --> E403["403 message: no permission"] --> X([End])
    P -- Yes --> B["2. Review AI fields next to CV text (badges: AI / MISSING / READ-ONLY)"]
    B --> C{"3. Wrong or missing data?"}
    C -- No --> X2([Back to ranked list - nothing saved])
    C -- Yes --> D["4. Edit field(s): field turns 'EDITED', original AI value shown"]
    D --> V{"5. Client-side validation OK?"}
    V -- No --> VE["Inline error under field, Save disabled"] --> D
    V -- Yes --> K{"HR action"}
    K -- Cancel --> M{"Unsaved changes?"}
    M -- Yes --> MC["Confirm dialog: Keep editing / Discard"]
    MC -- Keep editing --> D
    MC -- Discard --> X2
    K -- Save --> SV["6. PUT /api/candidates/:id (proposed)"]
    SV --> R{"Server response"}
    R -- "200" --> OK["7. Toast 'Saved n changes', audit row(s) stored, badges persist"] --> X3([End])
    R -- "400" --> VE2["Show server field errors, nothing overwritten"] --> D
    R -- "401" --> L["Redirect to login, keep draft in form state"]
    R -- "403" --> E403
    R -- "500 / timeout" --> SE["Banner: not saved, data unchanged, retry"] --> D
```

## 3. Step table

| # | Step | User action | System behaviour | Touchpoint / UI element (wireframe) | Pain point addressed |
|---|---|---|---|---|---|
| 1 | Open profile | Click *Preview CV* | Checks HR ownership of job (existing `GET /api/candidates/{id}?jobPostingId=`) | Frame A header, summary cards | — |
| 2 | Review | Reads fields vs CV text | Shows badge per field: AI (+confidence), MISSING, READ-ONLY | Left "Thông tin trích xuất", right "Nội dung CV gốc" | HR cannot see which data came from AI today |
| 3 | Identify issue | Notices wrong position / missing phone | Highlights matching text in CV panel (nice-to-have) | Yellow highlight in CV text | Manual search in long CV text |
| 4 | Edit | Changes value, adds skills | Field gets EDITED badge, shows original AI value + "restore" link, unsaved counter | Phone, Position, Skills fields | No way to correct data today |
| 5 | Validate | — | Inline validation, Save disabled while errors exist | Phone error message (N1) | — |
| 6 | Save | Clicks *Lưu thay đổi (n)* | Proposed `PUT` → transactional update + audit | Footer buttons | — |
| 7 | Confirm | Reads toast | Toast with fields changed, user, time; "last edited" card updates | Frame B1 | No traceability today |
| Alt | Cancel | Clicks *Hủy* with unsaved edits | Confirmation dialog | Frame B2 | Accidental loss of edits |
| Alt | Errors | — | 400 inline · 401 redirect · 403 message · 500 banner (data unchanged) | Frame B3 | — |

## 4. Open questions (to validate in UAT-S06/S07 and HR interviews)
1. Should HR be allowed to edit name/email when the CV differs from the account data?
2. Should edits by one HR be visible to other HR users of the same company?
3. Is "restore AI value" needed, or is the audit history enough?
