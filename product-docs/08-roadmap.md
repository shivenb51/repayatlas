# 8. Product roadmap

Phases are ordered by what must be learned first. The time frames are estimates for one small team.

| | **Phase 1: MVP** (built) | **Phase 2: Workflow** (next 2–3 months) | **Phase 3: Analytics** (after 6 months of real data) |
|---|---|---|---|
| Question it answers | Can one place replace the sheets? | Can we fix the step where cases stall? | Can we decide better, not just faster? |
| Features | Dashboard, borrowers and segments, case workflow, agent view, funnel, exports, contact-hour rule | 1. Reminder one day before a promise falls due<br>2. Contact pause for illness, bereavement or dispute<br>3. Later contact when the borrower asks for it<br>4. Bulk and rule-based assignment<br>5. Import loans and payments from a lender's file | 1. Roll rates between ageing buckets<br>2. Agent comparison adjusted for debt age<br>3. A/B tests on channel and timing<br>4. Recovery prediction, only if it beats the rules |
| Success measure | Every open case has an owner and a next step | Promise kept rate from 62% to 70% | Higher recovery at the same contact volume |
| Move on when | Managers use it for a full month-end review | The reminder test gives a clear answer | – |

## Why reminders come first

In the simulated data, 71 cases left the funnel between "promise made" and "promise kept", and 33 of them are still unpaid. That is the largest group of unpaid cases at any step.

**How to test it:** split new promises at random into two groups and send a reminder to one. To detect a rise from 62% to 70% with the usual 80% power, each group needs about **550 promises**. This dataset has about 90 promises a month, so a lender this small would need a year. The options are to test with a larger lender, look for a bigger effect, or accept weaker evidence. This needs a decision before anything is built.

## Why contact pauses are second

The RBI directions for NBFCs say agents must avoid contact during bereavement, medical emergencies, other calamities and marriage functions ([para 100Y(6)](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13672)). This has no effect on recovery numbers, but it is a duty and it protects people. RICE scores would rank it low, which shows a limit of the framework.

## Not planned

Lending decisions, credit scoring and legal case management. They solve different problems for different users.
