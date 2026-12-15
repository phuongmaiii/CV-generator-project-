# UAT Scenarios – HR Role

**Status:** Prepared – Execution Pending (no participant has run these yet)
**Plan:** [UAT_Test_Plan.md](./UAT_Test_Plan.md) · **Record results in:** [UAT_Feedback_Form.md](./UAT_Feedback_Form.md)

Legend for "Feature status": `Existing` = implemented in code · `Concept` = only wireframe exists (not implemented).

| ID | Scenario | Feature status | Participant instructions (what to give the user) | Expected result |
|---|---|---|---|---|
| UAT-S01 | Upload a CV | Existing (Candidate role) | "Log in as the candidate account we gave you, upload `cv_0001.pdf`." | Success toast; redirected to `/candidate/matches/{id}`; a new application appears on the candidate dashboard |
| UAT-S02 | Log in as HR and create a job | Existing | "Log in as HR. Create a job *Java Backend Developer* with description and requirements of your choice." | Job saved; redirected to `/hr-matches/{jobId}` |
| UAT-S03 | Review screening/matching results | Existing | "Look at the candidate list for your job. Which candidate would you contact first? Why?" | Candidates sorted by AI score (highest first); score shown as % |
| UAT-S04 | View extracted candidate information | Existing (read-only) | "Open the CV of the top candidate." | `/candidate-details/{id}` shows name, email, AI industry, AI position, full extracted text |
| UAT-S05 | Review extracted fields for correctness | Existing (read-only) | "Compare what the system shows with the original PDF (printed copy provided). Is anything wrong or missing?" | Participant can identify the correctness of industry/position; notes that phone/skills/education/experience are not shown as fields |
| UAT-S06 | Edit incorrect information | **Concept – NOT implemented** | Show [US-08_Wireframe.png](../06_Wireframes_User_Journey/US-08_Wireframe.png). "If you could fix the wrong field here, how would you expect it to work?" | Feedback collected on wireframe only. **Do not mark as Pass/Fail of software.** |
| UAT-S07 | Save changes | **Concept – NOT implemented** | Continue wireframe walkthrough: "What should happen after you press Save? After Cancel?" | Feedback on expected confirmation, validation messages, audit trail |
| UAT-S08 | Data access between companies | Existing | (Facilitator demo) open a job from another company with this HR account | Access denied (403) / no data shown |
| UAT-S09 | Log out | Existing | "Log out, then press the browser Back button." | Participant cannot use HR pages after logout (see BUG-02) |

## Closing questions (debrief)
1. What took the most effort today?
2. Did the AI score help you decide whom to contact? What would make you trust it more?
3. Which extracted fields matter most to you, and which were missing?
4. For editing extracted data (wireframe): what must the system remember (who changed what, when)?
5. Overall decision: Accept / Accept with changes / Reject — and why?
