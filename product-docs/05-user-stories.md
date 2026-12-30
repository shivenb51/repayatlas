# 5. User stories

All 14 stories are built. The last column names the requirement in the [PRD](04-prd.md).

| # | Story | Done when | PRD |
|---|---|---|---|
| **Manager** | | | |
| 1 | As a manager, I want to see overdue and recovered amounts for a chosen period, so that I know if we are improving. | Cards and charts follow the date filter and compare with the period before | D1, D2 |
| 2 | As a manager, I want to see the book by days past due, so that I can act before loans turn into NPAs. | Buckets add up to the total and open the matching borrowers | D3 |
| 3 | As a manager, I want to see how each KPI is calculated, so that I can defend it in a review. | The formula is beside the number and in the export | D1 |
| 4 | As a manager, I want to assign cases by free capacity, so that work is shared fairly. | Agents are listed with open cases against capacity | C2 |
| 5 | As a manager, I want to know which cases have no agent, so that none are forgotten. | A queue lists them and the page shows the longest wait | C2 |
| 6 | As a manager, I want overloaded agents flagged, so that I can move work early. | The rule and the agent's cases are one click away | A2 |
| 7 | As a manager, I want to see where cases drop out, so that I fix the right step. | Each drop is split into paid anyway and still unpaid | R1 |
| 8 | As a manager, I want to export a report, so that I can share it outside the tool. | The CSV matches the screen | R3 |
| **Agent** | | | |
| 9 | As an agent, I want a list of only my cases, so that I can focus on my work. | Other agents' cases are not visible or reachable | S1 |
| 10 | As an agent, I want each case to show its next step, so that I never guess. | One sentence and one main button on every open case | C3 |
| 11 | As an agent, I want to be stopped from scheduling at a wrong hour, so that I do not break the rules. | 21:30 is refused with a clear message | C3 |
| 12 | As an agent, I want to record a promise, so that I can follow it up. | Amount and date are saved and the case moves to Promised | C4 |
| 13 | As an agent, I want a case to close by itself when dues are cleared, so that nobody calls a borrower who has paid. | The final payment resolves the case and removes pending tasks | C5 |
| **Both** | | | |
| 14 | As a user, I want to find a borrower and see their EMI history, so that I understand them before contact. | Search by name, ID or city, then see every EMI | B1, B2 |

## One story in detail

**Story 11: contact hours**

- **Given** a case that is assigned to an agent
- **When** the agent schedules a WhatsApp message for 21:30
- **Then** nothing is saved, and the form says "Borrowers may only be contacted between 08:00 and 19:00"
- **And** the form stays open with the other details still filled in

Not covered: a borrower who asks to be contacted later. The RBI rule allows that, so it is on the roadmap.
