# 9. Success metrics and product analytics

All values are **simulated**, for 1 July to 31 December 2026. They show that the formulas work. They do not describe a real lender.

## Core metrics

| Metric | Formula | Worked example | Why it matters |
|---|---|---|---|
| **Recovery rate** | Amount recovered ÷ (overdue at the start + newly overdue) | ₹1,15,66,079 ÷ (₹16,55,414 + ₹1,29,97,149) = **78.9%** | Shows how much of the collectable money came back |
| **Repayment completion rate** | EMIs due and fully paid by the end date ÷ EMIs due | 4,913 ÷ 5,127 = **95.8%** | Shows the health of the book. 82.6% were paid on time |
| **Follow-up completion rate** | Completed follow-ups ÷ scheduled follow-ups | 2,723 ÷ 3,085 = **88.3%** | Early warning. It drops before recovery does |
| **Case resolution time** | Average days from case opened to dues cleared | **27.3 days** | Older debt is harder to collect |
| **Agent productivity** | Amount recovered on agents' cases ÷ completed follow-ups | ₹1,02,63,021 ÷ 2,723 = **₹3,769** | Return on each contact. Compare only similar cases |

## Supporting metrics

| Metric | Formula | Value |
|---|---|---|
| Promise kept rate | Kept ÷ (kept + broken) | 330 ÷ 531 = 62.1% |
| Case resolution rate | Cases opened in the period and now resolved ÷ cases opened | 457 ÷ 543 = 84.2% |
| PAR 30 | Principal on loans over 30 days late ÷ total principal outstanding | ₹69.1 L ÷ ₹12.5 Cr = 5.5% |

## The check that keeps the numbers honest

```
overdue at start + became overdue − recovered = overdue at end
₹16,55,414 + ₹1,29,97,149 − ₹1,15,66,079 = ₹30,86,484
```

This holds for any date range, and a test proves it. If a payment were lost or counted twice, the sum would break.

## Definitions people often mix up

| Question | Choice made here | Why |
|---|---|---|
| What is "recovered"? | Only money paid **after** the due date | EMIs paid on time are normal repayment. Including them would make recovery look far better |
| What is "outstanding"? | Principal only | Future interest has not been earned yet |
| Can overdue be more than outstanding? | Yes, on a nearly finished loan | Overdue includes interest. Outstanding does not |
| When is an EMI overdue? | From the day after its due date | The borrower has the full due date to pay |

## How each metric can mislead

- **Recovery rate** looks better over longer periods. The six-month rate is 78.9%, but single months are between 36% and 46%, because money that is not recovered counts again next month. Only compare periods of equal length.
- **Repayment completion** looks low for recent EMIs, because borrowers have had less time to pay.
- **Productivity** rewards large loans. One business loan can outweigh twenty small ones.
- **"Paid within 7 days"** is not proof that the contact worked. SMS reaches only 18.2% of borrowers but 22.5% paid within 7 days, close to calls at 25.1%. Many of those borrowers were going to pay anyway.

## Metric tree

```
Money recovered
├── Cases with an owner ......... time without an agent
├── Borrowers reached ........... follow-up completion, reach by channel
├── Promises made ............... promises ÷ borrowers reached
└── Promises kept ............... promise kept rate   ← weakest step

Guardrail: no contact outside 08:00–19:00
```
