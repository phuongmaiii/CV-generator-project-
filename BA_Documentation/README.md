# AI Recruitment Assistant – Business Analysis Portfolio

**Author:** [My Name] – Personal Portfolio Project
**Last updated:** 2026-12-15
**Source code analysed:** [repository root](../)

---

## English Summary

### Project overview
AI Recruitment Assistant is a web application for the Vietnamese IT job market. Candidates upload PDF CVs; the system extracts the text, classifies the candidate's industry and target position, and scores CVs against job descriptions. HR users post jobs and see candidates ranked by an AI match score. This folder contains the business-analysis work done on the existing application: requirements, process and system analysis, API documentation, testing, data analysis and planning.

### Business problem
Manual CV screening is slow and subjective: recruiters read CVs in different layouts, copy data by hand and compare skills with job descriptions without a consistent scoring method. Candidates receive no early feedback about their fit. *(The manual "As-is" process is an assumption until validated by HR interviews – see [Discovery](./09_Discovery_Research/Discovery_Notes.md).)*

### Proposed solution (as implemented)
- Role-based access for Candidates and HR (UUID token, 24 h expiry; HR e-mail domain check for 4 configured companies).
- CV upload → FastAPI `/parse-cv`: PDF text extraction (pdfplumber), SVM classification with rule-based fallback, regex e-mail/phone extraction.
- Match score = 55% TF-IDF cosine similarity + 45% keyword overlap; job recommendations for candidates (TopCV crawl with labelled DEMO fallback) and ranked candidate lists for HR.
- **Proposed, not implemented:** HR review & correction of extracted fields with audit trail (US-08, wireframe only).

### System architecture
React 19 + Vite + Ant Design → Spring Boot 4 (REST, JPA) → FastAPI (scikit-learn) → PostgreSQL. 26 REST operations (20 Spring Boot, 6 FastAPI) documented in OpenAPI 3.0 and Postman Collection v2.1. See [System Architecture](./04_System_Architecture/System_Architecture_and_Sequence_Flow.md).

### Testing results (executed 2026-12-15, local stack)
| Total | Pass | Fail | Blocked |
|---:|---:|---:|---:|
| 26 | 21 | 3 | 2 |

- Failures: international phone not extracted (TC-API-02); unknown job id returns 500 instead of 404 (TC-ERR-03); HR ranking returns 503 when more than 100 candidates exist (TC-BND-04, BUG-03).
- Blocked: 2 UI tests – browser automation could not connect to Chrome.
- Several functional tests were executed at **API level**; the browser UI part was not exercised.
- **UAT with a real HR user: not yet conducted** (package prepared).

### SQL analysis results (180 synthetic CVs, local PostgreSQL)
| Metric | Result |
|---|---|
| Production extraction – overall field-level accuracy (6 fields × 180 CVs) | **16.67%** (email 100%; phone 0%; name, skills, education, experience not extracted) |
| Research pipeline (not in production) – overall accuracy | 33.98%; skills item-level F1 0.74 |
| Position classifier exact match with ground-truth job title | 97.78% (generalisation **not verified** – possible overlap with training data) |
| HR Correction Rate | **Not calculable** – no correction data exists |
| Matching coverage | 100% of candidates, but **100% DEMO fallback** (TopCV returned HTTP 429) |

### Current limitations
Synthetic English-only dataset; local test environment only; no real UAT or HR interviews yet; production extracts only e-mail reliably; HR ranking breaks above 100 candidates; external job source blocked (HTTP 429); no HR edit feature.

### Future improvements
Fix BUG-03/BUG-04/BUG-07; integrate structured extraction (skills, education, experience); implement US-08 with audit log to enable HR Correction Rate; run UAT with ≥ 1 HR participant and 2–3 discovery interviews; secure FastAPI with an internal API key. See the [Planned Backlog](./10_Project_Management/Planned_Backlog.md).

---

## Document index

| Folder | Document | Purpose | Status |
|---|---|---|---|
| 01 | [BRD](./01_BRD/BRD_AI_Recruitment_Assistant.md) | Problem, objectives, scope, stakeholders, business requirements, KPIs | Completed |
| 02 | [FRD & User Stories](./02_FRD_User_Stories/FRD_and_User_Stories.md) | Functional requirements, rules, validation, 8 user stories with Given/When/Then | Completed |
| 03 | [Business Process Flow](./03_Business_Process_Flow/Business_Process_Flow.md) | As-is (assumed) and To-be swimlanes | Completed (As-is not validated) |
| 04 | [System Architecture & Sequence](./04_System_Architecture/System_Architecture_and_Sequence_Flow.md) | Architecture, sequence diagrams, gaps | Completed |
| 05 | [API Documentation](./05_API_Documentation/API_Documentation.md) · [openapi.yaml](./05_API_Documentation/openapi.yaml) · [Postman Collection](./05_API_Documentation/AI_Recruitment_Assistant.postman_collection.json) | 26 operations, errors, validation, timeouts | Completed |
| 06 | [US-08 User Journey](./06_Wireframes_User_Journey/US-08_User_Journey.md) · [Wireframe PNG](./06_Wireframes_User_Journey/US-08_Wireframe.png) · [Design Notes](./06_Wireframes_User_Journey/US-08_Design_Notes.md) | Journey & low-fi wireframe for the proposed edit feature | Completed (design only, not implemented/tested) |
| 07 | [Test Cases & Bugs](./07_Testing_UAT/Test_Cases_and_UAT.md) · [UAT Plan](./07_Testing_UAT/UAT_Test_Plan.md) · [UAT Scenarios](./07_Testing_UAT/UAT_Scenarios.md) · [Feedback Form](./07_Testing_UAT/UAT_Feedback_Form.md) · [UAT Report](./07_Testing_UAT/UAT_Execution_Report.md) | 26 executed/blocked test cases, bug reports, UAT package | Tests completed (2 Blocked); UAT Pending |
| 08 | [SQL Index](./08_SQL_Data_Analysis/SQL_Data_Analysis.md) · [Results](./08_SQL_Data_Analysis/SQL_Results.md) · [Definitions](./08_SQL_Data_Analysis/Metric_Definitions.md) · [Validation](./08_SQL_Data_Analysis/Data_Validation_Report.md) · [Import Guide](./08_SQL_Data_Analysis/Dataset_Import_Guide.md) · [Schema](./08_SQL_Data_Analysis/Database_Schema.sql) · [Queries](./08_SQL_Data_Analysis/SQL_Analysis.sql) | Dataset import and executed metrics | Completed (HR Correction Rate: no data) |
| 09 | [Interview Guide](./09_Discovery_Research/HR_Interview_Guide.md) · [Notes Template](./09_Discovery_Research/HR_Interview_Notes_Template.md) · [Discovery Notes](./09_Discovery_Research/Discovery_Notes.md) · [As-is Validation](./09_Discovery_Research/As_Is_Process_Validation.md) | HR discovery preparation | Pending (0 interviews) |
| 10 | [PM README](./10_Project_Management/README.md) · [Planned Backlog](./10_Project_Management/Planned_Backlog.md) · [CSV](./10_Project_Management/Planned_Backlog.csv) · [Epic Mapping](./10_Project_Management/Epic_Story_Mapping.md) | Planned product backlog (no sprint executed) | Completed (planning only) |
| 11 | [AI Usage & Validation Log](./11_AI_Usage_Log/AI_Usage_and_Validation_Log.md) | How AI was used and verified | Completed |

## Project status

| Completed | In Progress | Planned | Not Yet Included |
|---|---|---|---|
| BRD, FRD, 8 user stories, process & architecture diagrams, API docs (26 ops) | – | Real UAT with ≥ 1 HR participant | Executed sprints / Agile ceremonies |
| 24 of 26 test cases executed (21 Pass, 3 Fail) with evidence | – | 2–3 HR discovery interviews and As-is validation | Implementation of US-08 (edit & audit) |
| SQL import & analysis on 180 CVs | – | Re-run TC-UI-01/02 once browser automation or manual testing is available | HR Correction Rate (needs real correction data) |
| US-08 journey & wireframe (design only) | – | Bug fixes from the planned backlog | Production / real-user data analysis |
| Planned backlog, AI usage log | – | | Figma version of the wireframe |

## Known gaps / not verified
1. **UI tests TC-UI-01/02 Blocked** – enable Chrome remote debugging (`chrome://inspect/#remote-debugging`) or test manually.
2. **UAT and HR interviews Pending** – materials ready in folders 07 and 09.
3. **As-is process is assumed** until interviews validate it.
4. Position-classifier accuracy may be inflated by training/evaluation overlap (training split not documented).
5. All measurements come from a local test DB with synthetic data; no production data was used.
