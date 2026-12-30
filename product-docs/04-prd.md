# 4. Product requirements document

| | |
|---|---|
| Product | RepayAtlas, version 1.0 (MVP) |
| Status | Built as a portfolio project with synthetic data |
| Related | [Vision](01-product-vision.md), [User stories](05-user-stories.md), [Metrics](09-success-metrics.md) |

## Goals and non-goals

**Goals**
1. Every overdue case has one owner and one next step.
2. All screens and exports show the same number for the same question.
3. A manager can find an overloaded agent or a stalled stage in under a minute.
4. Contact outside 08:00–19:00 cannot be scheduled.

**Non-goals:** sending real messages, taking real payments, predicting behaviour with machine learning, and legal workflows.

## Functional requirements

| ID | Requirement | Acceptance criteria |
|---|---|---|
| **Dashboard** | | |
| D1 | Show portfolio, outstanding, overdue, recovered, recovery rate and active borrowers | Each card shows its formula. Values match a separate calculation from raw rows |
| D2 | Filter by date, loan type and repayment status | All cards and charts change together. An invalid date range gives a clear message |
| D3 | Show ageing buckets: Current, 1–30, 31–60, 61–90, 90+ | Buckets add up to the outstanding and overdue cards. Selecting one opens those borrowers |
| **Borrowers** | | |
| B1 | Search, filter, sort and page through borrowers | Search covers name, ID and city. The export matches the filtered list |
| B2 | Show a profile with full EMI history | Each EMI shows due date, paid amount, days late and status |
| B3 | Assign a segment by rule | The rule is shown on the profile |
| **Cases** | | |
| C1 | Open a case for an overdue borrower | Refused if nothing is overdue or a case is already open |
| C2 | Assign and reassign (managers only) | Agents are listed by free capacity. Pending tasks move to the new agent |
| C3 | Schedule a follow-up and log its result | Refused before 08:00 or after 19:00. Only one pending follow-up per case |
| C4 | Record a promise to pay | Refused if it is more than the overdue amount, in the past or over 30 days away |
| C5 | Record a simulated payment | Clears the oldest EMI first. Resolves the case when nothing is overdue |
| C6 | Escalate and return a case | A reason is required and saved in the history |
| C7 | Block closing a case while money is owed | The API refuses and states the amount |
| **Agents** | | |
| A1 | Compare agents on workload and results | Shows assigned, pending, follow-ups, resolution rate, days and amount recovered |
| A2 | Flag bottlenecks | Flag appears when open cases exceed capacity or follow-up completion is below 80% |
| **Analytics** | | |
| R1 | Show the repayment funnel with drop-offs | No stage is larger than the one before. Each drop is split into "paid anyway" and "still unpaid" |
| R2 | Show channel results, segments, completion and trends | Text says what followed a contact, not what it caused |
| R3 | Export five CSV reports | Each uses the same function as its screen |
| **Access** | | |
| S1 | Sign in as manager or agent | An agent sees only their own cases and borrowers. Another agent's case returns "not found" |

## Other requirements

- **Speed:** main pages answer in under one second with 1,000 loans.
- **Clarity:** every error says what went wrong and what to do.
- **Access:** works with a keyboard and on a phone, and never relies on colour alone.
- **Privacy:** synthetic data only. Phone numbers cannot be dialled.

## Success metrics

Definitions are in [document 9](09-success-metrics.md). The targets below are **starting hypotheses**. No lender has used this product.

| Metric | Simulated baseline (Jul–Dec 2026) | First target | Why this one |
|---|---|---|---|
| **Promise kept rate** (main metric) | 62.1% | 70% | Most unpaid cases stall here |
| Follow-up completion rate | 88.3% | 93% | Shows whether work gets done |
| Oldest case without an agent | 21 days | 2 days | A case with no owner earns nothing |
| **Guardrail:** contacts scheduled outside allowed hours | 0 | 0 | Recovery must never improve by breaking this |

## Risks and open questions

| Risk | Response |
|---|---|
| Managers rank agents by rupees alone | The page warns that older debt recovers less. Phase 3 adds a fair comparison |
| Payment data arrives late, so paid borrowers get called | Needs a payment feed. Not solved in the MVP |
| Contact limits in the product may be read as full compliance | The scope says clearly what is not covered |
| Should a disputed loan pause all contact? | Open. Needs a legal view |
