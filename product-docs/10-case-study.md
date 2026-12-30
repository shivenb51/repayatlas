# 10. Case study: RepayAtlas

**A collections platform that shows where overdue money gets stuck, and why.**

| | |
|---|---|
| Type | Portfolio project, synthetic data |
| Covers | Product discovery, prioritization, design, full-stack build, analytics |
| Stack | React, Tailwind CSS, FastAPI, PostgreSQL, Pandas |

> **Simulated, not real.** Every number below comes from a generated dataset of 1,000 fictional borrowers. No lender has used RepayAtlas and no money was recovered.

## Problem

When an EMI is missed, the case, the call notes and the payment often sit in different places. Managers cannot see who owns what, and teams calculate "recovery rate" differently. From 1 January 2027, new RBI rules also restrict how and when borrowers can be contacted.

## Research

The project compares Credgenics, Spocto X and DPDzero using public pages, and draws on the RBI directions for NBFCs. All three platforms lead with AI and many channels. RepayAtlas does something smaller: **visible rules and numbers that always add up.**

There are three hypothetical personas and a plan for about 15 interviews. **The interviews have not been done yet,** so user needs are still assumptions.

## User needs

| User | Need | Response |
|---|---|---|
| Manager | "Where is the money stuck?" | Ageing strip, funnel, bottleneck flags |
| Agent | "What do I do next?" | One sentence and one button on each case |
| Borrower | "Contact me fairly" | No contact outside 08:00–19:00 |

## Prioritization

Ten features were scored with RICE and seven were built. The score was overridden once: funnel analytics went in ahead of bulk assignment, because it tells the team what to fix next.

## Solution

![Dashboard](../docs/screenshots/01-dashboard.png)
*The ageing strip shows the whole book on one line. Darker means older debt.*

![Case workflow](../docs/screenshots/05-case-workflow.png)
*Each case shows its stage, its next step and its full history.*

![Contact-hour rule](../docs/screenshots/06-contact-window-rule.png)
*A message at 21:30 is refused, with the reason.*

![Agent performance](../docs/screenshots/08-agents.png)
*Effort and results side by side, with overloaded agents flagged.*

## What the simulated data shows

| Metric, Jul–Dec 2026 | Simulated value |
|---|---|
| Recovery rate | 78.9% |
| EMIs fully paid | 95.8% (82.6% on time) |
| Case resolution time | 27.3 days |
| Promise kept rate | 62.1% |

**Three observations, and what each would lead to:**

1. **Promises are the weak step.** 71 cases left the funnel after a promise. 38 paid anyway and 33 are still unpaid. This made promise reminders the first Phase 2 feature.
2. **Some follow-up effort may be wasted.** 37% of resolved cases cleared with no promise on record. A digital reminder first, and an agent later, is worth testing.
3. **The top earner is also overloaded.** Kabir recovered the most (₹14.7 lakh) but completed only 73.9% of follow-ups and holds 14 cases against a capacity of 12. A ranking by rupees would have hidden this.

These patterns exist because of the probabilities written into the data generator. They show that the product can **find** such patterns. They are not facts about borrowers.

## Trade-offs

| Chosen | Over | Because |
|---|---|---|
| Rules | Machine learning | Synthetic data would only teach a model the assumptions behind it |
| One loan per borrower | Many loans | It keeps the model easy to explain. A real lender needs many |
| Recalculating balances each time | Stored daily balances | It cannot go stale. It would not scale to a million loans |
| Blocking bad hours | Showing a warning | A warning can be ignored |

## A bug that changed the product

Early screenshots showed many cases with "None planned" as the next follow-up. The seed script was dropping any task scheduled for the same day, so 46 of 122 cases were stuck. All KPI tests still passed, because the numbers were correct for wrong data. It was fixed, and a new test now checks that every case with an agent has a next step. The lesson is that correct calculations do not prove the data makes sense.

## What comes next

1. Run the interviews, starting with whether small lenders still use spreadsheets.
2. Test promise reminders. It needs about 550 promises per group, which this dataset would take a year to reach.
3. Add contact pauses for illness, bereavement and disputes.
