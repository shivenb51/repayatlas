# 1. Product vision and problem statement

**Vision:** every overdue loan has an owner, a next step and a fair process, and managers can trust the numbers that describe it.

## The problem

When an EMI is missed, three things often go wrong in a lender's collections team. These are assumptions to test with the interview plan in [document 3](03-personas-and-journeys.md).

| Problem | What it leads to |
|---|---|
| Overdue loans, call notes and payments sit in separate sheets and systems | Nobody can say what happened on a case or who owns it |
| Work is handed out by habit, not by workload | Some agents are overloaded while others have spare capacity |
| Teams define "recovery rate" in different ways | Managers argue about the number instead of acting on it |

There is also a deadline. The RBI issued new rules on recovery conduct on 6 August 2026, and they apply from **1 January 2027** ([PIB](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2356125&reg=48&lang=2)). For NBFCs, contact is allowed only between 08:00 and 19:00 unless the borrower asks otherwise ([RBI, para 100Y(4)](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13672)). A sheet cannot enforce that. A workflow tool can.

## Who it is for

| User | Main need |
|---|---|
| **Collections manager** (primary) | See where money is stuck and move work to fix it |
| **Collection agent** (primary) | Know which borrower to contact next, and record the result quickly |
| **Borrower** (affected, not a user) | Be contacted at a fair time, and not be asked twice about something already agreed |

The buyer is the lender: a bank, NBFC or digital lender.

## Objectives

1. Give every overdue case one owner and one visible next step.
2. Make each KPI traceable to the rows behind it.
3. Show managers where cases stall and who is overloaded.
4. Block contact outside permitted hours.

## Value proposition

For small and mid-size lenders whose collections run on spreadsheets, RepayAtlas puts dues, cases, promises and recovery numbers in one place. Every rule and every KPI is visible, so teams can explain each decision to an auditor or a borrower.

## Scope

| In scope | Out of scope, and why |
|---|---|
| Dashboard, borrower list and profile, case workflow, agent view, analytics, CSV exports | **Real calls, messages or payments:** need licences, consent and partners |
| Rule-based segments | **AI scoring:** rules come first, because they are explainable and give a baseline to beat |
| Contact-hour rule | **Full RBI compliance:** call recording, agent certification and visit notices are not covered |
| Manager and agent roles | **Borrower app, legal notices, field app:** large products in their own right |
