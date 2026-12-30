# 6. Feature prioritization (RICE)

**RICE = Reach × Impact × Confidence ÷ Effort**

- **Reach:** cases affected each month. The synthetic data opens about 90 cases and records about 56 cases with a promise each month.
- **Impact:** 3 = large, 2 = medium, 1 = small.
- **Confidence:** how sure we can be, given that no interviews have been done.
- **Effort:** estimated person-weeks for one developer.

Impact, confidence and effort are estimates. The score starts a discussion. It does not end it.

| # | Feature | Reach (cases a month) | Impact | Confidence | Effort (person-weeks) | RICE | Decision |
|---|---|---|---|---|---|---|---|
| 1 | Borrower list with DPD segments | 90 | 3 | 90% | 1.5 | **162** | MVP |
| 2 | Follow-up scheduling with contact-hour rule | 90 | 2 | 90% | 1 | **162** | MVP |
| 3 | Promise-to-pay tracking | 56 | 3 | 80% | 1 | **134** | MVP |
| 4 | Case assignment and status workflow | 90 | 3 | 90% | 2 | **122** | MVP |
| 5 | Agent performance and workload view | 90 | 2 | 80% | 1.5 | **96** | MVP |
| 6 | Collections dashboard with one KPI definition | 90 | 2 | 90% | 2 | **81** | MVP |
| 7 | Bulk and rule-based case assignment | 90 | 1 | 70% | 1 | **63** | Phase 2 |
| 8 | Funnel and channel analytics | 90 | 1 | 80% | 1.5 | **48** | MVP (override) |
| 9 | Automatic promise reminders | 56 | 2 | 70% | 2 | **39** | Phase 2 |
| 10 | Recovery prediction model | 90 | 2 | 30% | 6 | **9** | Phase 3 or never |

## Why the MVP looks like this

**The top six features form one loop:** find overdue borrowers, assign them, contact them, record the promise, then measure the result. Remove any one and the loop breaks.

**One override: funnel and channel analytics.** Its score is below bulk assignment, but it went in first. Without the funnel, nobody would know that kept promises are the weak step, so Phase 2 would be a guess. Bulk assignment saves clicks. The funnel decides what to build next.

## What waits, and why

| Feature | Reason to wait | What would bring it forward |
|---|---|---|
| Bulk assignment | At about 90 new cases a month, assigning one by one is bearable | A lender with 1,000+ new cases a month |
| Promise reminders | Needs a messaging provider and borrower consent. The MVP only simulates messages | It is first in Phase 2, because the funnel points here |
| Recovery prediction | Low confidence. It needs real outcomes, and synthetic data would only teach the model the assumptions behind it | Six or more months of real repayment data, and rules that have stopped improving |

## How sensitive is this?

If automatic reminders took one week instead of two, their score would double to 78 and pass bulk assignment. The effort estimate is therefore the first thing to check with an engineer.
