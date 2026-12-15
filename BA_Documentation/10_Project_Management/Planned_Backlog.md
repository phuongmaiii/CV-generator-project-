# Planned Product Backlog

| Item | Value |
|---|---|
| Status | **Planned Product Backlog – no sprint has been executed** |
| Built from | [BRD](../01_BRD/BRD_AI_Recruitment_Assistant.md), [FRD & User Stories](../02_FRD_User_Stories/FRD_and_User_Stories.md), bugs in [Test_Cases_and_UAT.md](../07_Testing_UAT/Test_Cases_and_UAT.md), gaps in [System Architecture](../04_System_Architecture/System_Architecture_and_Sequence_Flow.md) |
| Import file | [Planned_Backlog.csv](./Planned_Backlog.csv) (Jira: *System → External system import → CSV*; Notion: *Import → CSV*; Trello: via CSV power-up) |

**Status values used:** `Done (in code)` = functionality already exists and was verified by a test case on 2026-12-15 · `To Do` = not started · `Done (documented)` = documentation-only item. No item is "In Progress" because no sprint is running.

## Backlog by priority

| Priority | Epic | Story | Task | Status | Dependency |
|---|---|---|---|---|---|
| High | EP-05 Candidate Screening | US-06 | Chunk ranked scoring in batches ≤ 100 (BUG-03) | To Do | – |
| High | EP-02 CV Processing | US-03 | Persist `phone` from `/parse-cv` (BUG-04) | To Do | – |
| High | EP-02 CV Processing | US-03 | Integrate name/skills/education/experience extraction into production | To Do | Research NER pipeline |
| High | EP-06 HR Review & Correction | US-08 | Validate wireframe with HR (UAT-S06/S07) | To Do | UAT session |
| High | EP-06 HR Review & Correction | US-08 | Audit table migration | To Do | – |
| High | EP-06 HR Review & Correction | US-08 | `PUT /api/candidates/{id}` + validation + transactional audit | To Do | Audit table |
| High | EP-06 HR Review & Correction | US-08 | Edit mode on CandidateDetails (AI vs Edited badges) | To Do | PUT endpoint |
| High | EP-07 Security & Platform | – | Internal API key Spring Boot → FastAPI (BUG-05) | To Do | – |
| High | EP-08 Discovery & Validation | – | 2–3 HR discovery interviews; real UAT | To Do | Local stack |
| Medium | EP-04 HR Job Management | US-05 | 404 instead of 500 for unknown job id (TC-ERR-03) | To Do | – |
| Medium | EP-04 HR Job Management | US-05 | Server-side `@Valid` on job payload | To Do | – |
| Medium | EP-01 Account & Access | US-02 | HR logout via `AuthContext.logout` (BUG-02) | To Do | – |
| Medium | EP-01 Account & Access | US-02 | Fix RoleSelect route (BUG-01) | To Do | – |
| Medium | EP-01 Account & Access | US-01 | Frontend password min-length check | To Do | – |
| Medium | EP-02 CV Processing | US-03 | International phone regex (TC-API-02) | To Do | – |
| Medium | EP-05 Candidate Screening | US-06 | Server-side pagination for `/ranked` | To Do | BUG-03 fix |
| Medium | EP-05 Candidate Screening | US-07 | Inject configured RestTemplate in AiMatchingService | To Do | – |
| Medium | EP-06 HR Review & Correction | US-08 | HR Correction Rate report | To Do | Real HR edits |
| Low | EP-05 Candidate Screening | US-07 | UI for `POST /api/candidates/match-jd` | To Do | – |
| Low | EP-03 Job Matching | US-04 | Async TopCV crawl (G-04); handle HTTP 429 from TopCV | To Do | – |
| Low | EP-01 Account & Access | – | Spring Security filter (G-06) | To Do | – |
| Low | EP-02 CV Processing | – | Pin scikit-learn version (BUG-06) | To Do | – |

Already delivered functionality (status `Done (in code)`) is listed in the CSV for traceability: US-01…US-06 core tasks.
