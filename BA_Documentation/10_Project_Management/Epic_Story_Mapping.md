# Epic – Story Mapping

```mermaid
flowchart LR
    EP01["EP-01 Account & Access"] --> US01["US-01 HR registration with corporate domain"]
    EP01 --> US02["US-02 Secure login & session"]
    EP02["EP-02 CV Processing"] --> US03["US-03 Upload & parse CV"]
    EP03["EP-03 Job Matching for Candidates"] --> US04["US-04 Saved recommendations & refresh"]
    EP04["EP-04 HR Job Management"] --> US05["US-05 Job posting CRUD"]
    EP05["EP-05 Candidate Screening for HR"] --> US06["US-06 Ranked candidates & CV preview"]
    EP05 --> US07["US-07 Quick CV-JD match (partial)"]
    EP06["EP-06 HR Review & Correction"] --> US08["US-08 Review & edit extracted fields (proposed)"]
    EP07["EP-07 Security & Platform"] --> TE["Technical enablers"]
    EP08["EP-08 Discovery & Validation"] --> RS["Interviews & UAT"]
```

| Epic | Business requirement (BRD) | User stories | Implementation status | Verified by |
|---|---|---|---|---|
| EP-01 Account & Access | BR-01, BR-02 | US-01, US-02 | Existing | TC-VAL-04, TC-VAL-05, TC-BND-03, TC-SEC-02 |
| EP-02 CV Processing | BR-03, BR-04 | US-03 | Existing (phone not stored; no skills/education/experience) | TC-API-01, TC-FNC-01, TC-ERR-02, SQL A1 |
| EP-03 Job Matching for Candidates | BR-05 | US-04 | Existing (TopCV returned HTTP 429 → DEMO only in local test) | TC-API-06, TC-FNC-02, SQL C3 |
| EP-04 HR Job Management | BR-06 | US-05 | Existing (500 on unknown id) | TC-FNC-03, TC-ERR-03, TC-SEC-01 |
| EP-05 Candidate Screening for HR | BR-06 | US-06, US-07 | US-06 Existing (fails > 100 CVs); US-07 Partially Implemented | TC-FNC-04, TC-BND-02, BUG-03 |
| EP-06 HR Review & Correction | BR-07 | US-08 | Proposed (wireframe only) | – |
| EP-07 Security & Platform | Constraints (BRD §8) | – | Partially | BUG-05, ENV-01 |
| EP-08 Discovery & Validation | – | – | Planned | – |
