# UAT Execution Report

| Item | Value |
|---|---|
| Overall UAT status | **Pending – not yet executed with a real participant** |
| Report last updated | 2026-12-15 |
| Participants completed | 0 of target 1–3 |
| Sign-off | Not signed |

> [!IMPORTANT]
> This report intentionally contains **no results**. No real HR user has used the application yet. The tables below are to be filled in after real sessions, using the notes in [UAT_Feedback_Form.md](./UAT_Feedback_Form.md).

## 1. Readiness (verified by the project owner on 2026-12-15)

| Readiness item | Status | Evidence |
|---|---|---|
| Local stack can run (Postgres + FastAPI + Spring Boot) | See Priority 1 results in [Test_Cases_and_UAT.md](./Test_Cases_and_UAT.md) §1 | System-test execution log in `evidence/` |
| UAT plan, scenarios, feedback form | Ready | [UAT_Test_Plan.md](./UAT_Test_Plan.md), [UAT_Scenarios.md](./UAT_Scenarios.md), [UAT_Feedback_Form.md](./UAT_Feedback_Form.md) |
| Edit feature (US-08) | **Not implemented** – wireframe only | [US-08_Wireframe.png](../06_Wireframes_User_Journey/US-08_Wireframe.png) |

## 2. Quick instruction sheet (how to run the session)
1. Start the stack (see [Dataset_Import_Guide.md](../08_SQL_Data_Analysis/Dataset_Import_Guide.md) §2) and open `http://localhost:5173`.
2. Pre-create one HR account (company *FPT Software*, email ending `@fpt.com.vn`) and upload 3–5 sample CVs with a candidate account. Keep total candidates ≤ 100 (BUG-03).
3. Print one sample CV PDF so the participant can compare it with the extracted text (UAT-S05).
4. Run the 30-minute session as described in [UAT_Test_Plan.md](./UAT_Test_Plan.md) §6. Use participant IDs `P1`, `P2`…
5. Copy the results into §3–§5 below the same day. Quote the participant; don't paraphrase into positive language.

## 3. Results summary (fill after sessions)

| Scenario | P1 | P2 | P3 | Notes |
|---|---|---|---|---|
| UAT-S01 Upload a CV | | | | |
| UAT-S02 Create job | | | | |
| UAT-S03 Matching results | | | | |
| UAT-S04 View extracted info | | | | |
| UAT-S05 Review extracted fields | | | | |
| UAT-S06 Edit (concept) | | | | |
| UAT-S07 Save (concept) | | | | |
| UAT-S08 Cross-company access | | | | |
| UAT-S09 Log out | | | | |

## 4. Issues found (fill after sessions)
| ID | Scenario | Description | Severity | Linked bug |
|---|---|---|---|---|

## 5. Feedback themes & decision (fill after sessions)
- Recurring themes:
- Requirement changes proposed (link to BRD/FRD updates):
- Overall decision per participant:
