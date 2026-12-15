# UAT Test Plan – AI Recruitment Assistant (HR Role)

| Item | Value |
|---|---|
| Document status | **Prepared – Execution Pending** |
| Prepared on | 2026-12-15 |
| Author | [My Name] – Personal Portfolio Project |
| Related docs | [UAT_Scenarios.md](./UAT_Scenarios.md), [UAT_Feedback_Form.md](./UAT_Feedback_Form.md), [UAT_Execution_Report.md](./UAT_Execution_Report.md), [Test_Cases_and_UAT.md](./Test_Cases_and_UAT.md) |

> [!IMPORTANT]
> No UAT session has been conducted yet. This plan prepares the session; results must only be recorded after a **real participant** has used the application.

## 1. Objective
Confirm, with at least one real person acting as an HR/Recruiter, that the current application supports the HR screening workflow (job posting → ranked candidates → CV review) and collect feedback on the planned HR edit capability (US-08).

## 2. Scope

| In UAT scope (feature exists in code) | Shown as concept only (feature NOT implemented) |
|---|---|
| Candidate CV upload (`/upload-cv`) – used to prepare test data | **Editing incorrect extracted fields & saving (US-08)** – there is no edit UI or `PUT /api/candidates/{id}` endpoint. Participant reviews the [US-08 wireframe](../06_Wireframes_User_Journey/US-08_Wireframe.png) and gives feedback instead. |
| HR registration/login, job creation, ranked candidate list, "Preview CV" page | Phone / skills / education / experience as structured fields (not stored by the backend) |

## 3. Participants & Roles

| Role | Who | Responsibility |
|---|---|---|
| UAT participant (HR) | 1–3 people with HR/recruiting experience (or a person briefed to act as HR) | Performs scenarios, thinks aloud, gives feedback |
| Facilitator | Project owner | Explains goal, does not guide clicks, observes |
| Note-taker | Project owner or a friend | Fills [UAT_Feedback_Form.md](./UAT_Feedback_Form.md) |

## 4. Environment & Test Data

| Item | Setup |
|---|---|
| Stack | Local: PostgreSQL (docker, port 5433), FastAPI `:8000`, Spring Boot `:8080`, React `:5173` – start-up steps in [Dataset_Import_Guide.md](../08_SQL_Data_Analysis/Dataset_Import_Guide.md) §2 |
| HR account | Facilitator pre-creates e.g. `uat.hr@fpt.com.vn` (company *FPT Software*) |
| Candidate data | Facilitator uploads 3–5 PDFs from `data/synthetic_cv_pdfs/` with a candidate account before the session |
| Recording | Screen recording **only with consent**; otherwise written notes |

## 5. Entry / Exit Criteria
- **Entry:** all 4 services running; HR account and ≥3 candidate CVs exist; known open bugs (BUG-01…BUG-07, ENV-01 in [Test_Cases_and_UAT.md](./Test_Cases_and_UAT.md)) explained to the participant beforehand.
- **Exit:** every scenario in [UAT_Scenarios.md](./UAT_Scenarios.md) marked Pass / Fail / Not Executed with the participant's own words recorded; participant gives an overall acceptance decision.

## 6. Session Instructions (for the facilitator) – ~30 minutes
1. **(2 min) Intro & consent** – explain purpose ("we test the software, not you"), ask permission to take notes/record, assign an anonymous ID (`P1`, `P2`…). Do not record full name, phone or employer.
2. **(3 min) Context** – "You are a recruiter at FPT Software hiring a Java Backend Developer."
3. **(20 min) Scenarios** – hand over [UAT_Scenarios.md](./UAT_Scenarios.md) one scenario at a time. Ask the participant to think aloud. Do not help unless they are blocked > 2 minutes (record that as an issue).
4. **(5 min) Debrief** – ask the closing questions in the feedback form; ask for an overall decision: *Accept / Accept with changes / Reject*.
5. **After the session** – copy notes into [UAT_Execution_Report.md](./UAT_Execution_Report.md); log new defects as `BUG-xx` in [Test_Cases_and_UAT.md](./Test_Cases_and_UAT.md).

## 7. Risks
| Risk | Mitigation |
|---|---|
| Participant cannot test editing (feature missing) | Use wireframe walkthrough; clearly label as concept feedback |
| TopCV crawl unavailable → DEMO data | Explain the "Dữ liệu minh hoạ" tag beforehand |
| HR ranking fails when DB has > 100 candidates (BUG-03) | Use a DB with ≤ 100 candidates for the UAT session |
