"""Every KPI in RepayAtlas is calculated here, in SQL, from loan-level rows.

Two kinds of number:
  * balances   (outstanding, overdue, DPD) describe the book at the close of `to`
  * activity   (recovered, EMIs due, cases) add up what happened between `start` and `to`

The recovery figures always reconcile:
  opening overdue + newly overdue - recovered = closing overdue
"""
from dataclasses import dataclass
from datetime import date, timedelta

from app.config import DATA_START

BUCKETS = ["Current", "1-30", "31-60", "61-90", "90+"]
SEGMENTS = {
    "Reliable":      ("DPD 0 and at most 1 of the last 6 EMIs paid late", "Send the normal reminder only"),
    "Irregular":     ("DPD 0 but 2 or more of the last 6 EMIs paid late", "Remind 3 days before the due date"),
    "Early overdue": ("DPD 1 to 30 with fewer than 4 of the last 6 EMIs late", "Contact digitally, then call"),
    "At risk":       ("DPD 31 to 90, or DPD 1 to 30 with 4 or more of the last 6 EMIs late", "Assign an agent and agree a payment date"),
    "Critical":      ("DPD above 90 (NPA)", "Escalate to a senior agent"),
}

KPI_DEFINITIONS = {
    "total_portfolio":   ("Total loan portfolio", "Sum of principal disbursed on all loans up to the end date"),
    "outstanding":       ("Outstanding amount", "Principal disbursed − principal repaid, at the end date"),
    "overdue":           ("Overdue amount", "Unpaid part of every EMI whose due date has passed, at the end date"),
    "recovered":         ("Amount recovered", "Payments received after the EMI's due date, within the period"),
    "recovery_rate":     ("Recovery rate", "Amount recovered ÷ (overdue at period start + EMIs that became overdue in the period)"),
    "active_borrowers":  ("Active borrowers", "Borrowers whose loan is not fully repaid at the end date"),
    "par30":             ("PAR 30", "Principal outstanding on loans more than 30 days past due ÷ total principal outstanding"),
    "completion_rate":   ("Repayment completion rate", "EMIs due in the period and fully paid by the end date ÷ EMIs due in the period"),
    "on_time_rate":      ("On-time payment rate", "EMIs due in the period and fully paid by their due date ÷ EMIs due in the period"),
    "followup_rate":     ("Follow-up completion rate", "Completed follow-ups ÷ follow-ups scheduled in the period (completed + missed + pending)"),
    "resolution_rate":   ("Case resolution rate", "Cases opened in the period that are now resolved ÷ cases opened in the period"),
    "resolution_days":   ("Case resolution time", "Average days from case opened to dues cleared, for cases resolved in the period"),
    "productivity":      ("Agent productivity", "Amount recovered on an agent's cases ÷ follow-ups the agent completed"),
    "promise_kept_rate": ("Promise kept rate", "Promises kept ÷ promises that were kept or broken, for promises made in the period"),
}


@dataclass
class Filters:
    start: date
    to: date
    loan_type: str | None = None
    repayment_status: str | None = None

    def params(self) -> dict:
        return {"start": self.start, "to": self.to, "loan_type": self.loan_type, "status": self.repayment_status}

    def previous(self) -> "Filters | None":
        """The equally long period just before this one, if we have data for all of it.

        Whole months are compared with whole months: Jul-Dec against Jan-Jun, not against 184 days.
        """
        if self.start.day == 1 and (self.to + timedelta(days=1)).day == 1:
            months = (self.to.year - self.start.year) * 12 + self.to.month - self.start.month + 1
            index = self.start.year * 12 + self.start.month - 1 - months
            start = date(index // 12, index % 12 + 1, 1)
        else:
            start = self.start - (self.to - self.start) - timedelta(days=1)
        # A status filter picks loans by their state on the end date, so two periods would compare different loans.
        if start < DATA_START or self.repayment_status:
            return None
        return Filters(start, self.start - timedelta(days=1), self.loan_type)


# Loans that match the filters, with their state at the close of the end date.
SNAP = """snap AS MATERIALIZED (
    SELECT * FROM loan_snapshot(%(to)s)
    WHERE (%(loan_type)s::text IS NULL OR loan_type = %(loan_type)s)
      AND (%(status)s::text IS NULL OR repayment_status = %(status)s)
)"""

# Per EMI: how much was already unpaid when the due date passed.
MISSED = """missed AS (
    SELECT i.id, i.loan_id, i.due_date,
           i.amount_due - COALESCE(SUM(p.amount) FILTER (WHERE p.paid_on <= i.due_date), 0) AS amount
    FROM installments i JOIN snap USING (loan_id) LEFT JOIN payments p ON p.installment_id = i.id
    WHERE i.due_date < %(to)s GROUP BY i.id
)"""


def ratio(part, whole):
    return round(100 * part / whole, 1) if whole else None


def portfolio_kpis(conn, f: Filters) -> dict:
    p = f.params()
    row = conn.execute(f"""
        WITH {SNAP}, {MISSED},
        overdue_payments AS (
            SELECT p.amount, p.paid_on FROM payments p
            JOIN installments i ON i.id = p.installment_id JOIN snap ON snap.loan_id = p.loan_id
            WHERE p.paid_on > i.due_date AND p.paid_on <= %(to)s
        ),
        emis AS (
            SELECT i.amount_due,
                   COALESCE(SUM(p.amount) FILTER (WHERE p.paid_on <= %(to)s), 0) AS paid,
                   COALESCE(SUM(p.amount) FILTER (WHERE p.paid_on <= i.due_date), 0) AS paid_on_time
            FROM installments i JOIN snap USING (loan_id) LEFT JOIN payments p ON p.installment_id = i.id
            WHERE i.due_date BETWEEN %(start)s AND %(to)s GROUP BY i.id
        )
        SELECT (SELECT COALESCE(SUM(principal), 0) FROM snap) AS total_portfolio,
               (SELECT COALESCE(SUM(principal_outstanding), 0) FROM snap) AS outstanding,
               (SELECT COALESCE(SUM(overdue_amount), 0) FROM snap) AS overdue,
               (SELECT COUNT(*) FROM snap WHERE repayment_status <> 'Closed') AS active_borrowers,
               (SELECT COALESCE(SUM(principal_outstanding), 0) FROM snap WHERE dpd > 30) AS par30_amount,
               (SELECT COALESCE(SUM(amount), 0) FROM missed WHERE due_date < %(start)s - 1) AS missed_before,
               (SELECT COALESCE(SUM(amount), 0) FROM missed WHERE due_date >= %(start)s - 1) AS newly_overdue,
               (SELECT COALESCE(SUM(amount), 0) FROM overdue_payments WHERE paid_on < %(start)s) AS recovered_before,
               (SELECT COALESCE(SUM(amount), 0) FROM overdue_payments WHERE paid_on >= %(start)s) AS recovered,
               (SELECT COUNT(*) FROM emis) AS emis_due,
               (SELECT COUNT(*) FROM emis WHERE paid >= amount_due) AS emis_completed,
               (SELECT COUNT(*) FROM emis WHERE paid_on_time >= amount_due) AS emis_on_time
    """, p).fetchone()
    opening = row.pop("missed_before") - row.pop("recovered_before")
    row["opening_overdue"] = opening
    row["recovery_rate"] = ratio(row["recovered"], opening + row["newly_overdue"])
    row["par30"] = ratio(row["par30_amount"], row["outstanding"])
    row["completion_rate"] = ratio(row["emis_completed"], row["emis_due"])
    row["on_time_rate"] = ratio(row["emis_on_time"], row["emis_due"])
    return row


def ageing(conn, f: Filters) -> list[dict]:
    rows = conn.execute(f"""WITH {SNAP} SELECT bucket, COUNT(*) AS borrowers,
            SUM(principal_outstanding) AS outstanding, SUM(overdue_amount) AS overdue
        FROM snap WHERE repayment_status <> 'Closed' GROUP BY bucket""", f.params()).fetchall()
    found = {r["bucket"]: r for r in rows}
    return [found.get(b, {"bucket": b, "borrowers": 0, "outstanding": 0, "overdue": 0}) for b in BUCKETS]


def monthly_trend(conn, f: Filters) -> list[dict]:
    """EMIs due, money collected, money recovered and closing overdue for each month in the period."""
    rows = conn.execute(f"""
        WITH {SNAP},
        months AS (
            SELECT GREATEST(m::date, %(start)s::date) AS a,
                   LEAST((m + INTERVAL '1 month - 1 day')::date, %(to)s::date) AS b
            FROM generate_series(date_trunc('month', %(start)s::date), %(to)s::date, INTERVAL '1 month') m
        ),
        closing AS (
            SELECT b, SUM(s.overdue_amount) AS overdue FROM months CROSS JOIN LATERAL loan_snapshot(b) s
            WHERE s.loan_id IN (SELECT loan_id FROM snap) GROUP BY b
        )
        SELECT to_char(a, 'YYYY-MM') AS month,
          (SELECT COALESCE(SUM(amount_due), 0) FROM installments JOIN snap USING (loan_id)
            WHERE due_date BETWEEN a AND b) AS due,
          (SELECT COALESCE(SUM(amount), 0) FROM payments JOIN snap USING (loan_id)
            WHERE paid_on BETWEEN a AND b) AS collected,
          (SELECT COALESCE(SUM(p.amount), 0) FROM payments p JOIN snap USING (loan_id)
             JOIN installments i ON i.id = p.installment_id
            WHERE p.paid_on BETWEEN a AND b AND p.paid_on > i.due_date) AS recovered,
          COALESCE(closing.overdue, 0) AS overdue
        FROM months LEFT JOIN closing USING (b) ORDER BY a""", f.params()).fetchall()
    for r in rows:
        # recovered + closing overdue = everything that was collectable that month
        r["recovery_rate"] = ratio(r["recovered"], r["recovered"] + r["overdue"])
    return rows


def by_loan_type(conn, f: Filters) -> list[dict]:
    rows = conn.execute(f"""WITH {SNAP} SELECT loan_type, COUNT(*) AS borrowers,
            SUM(principal_outstanding) AS outstanding, SUM(overdue_amount) AS overdue,
            COALESCE(SUM(principal_outstanding) FILTER (WHERE dpd > 30), 0) AS par30_amount
        FROM snap WHERE repayment_status <> 'Closed' GROUP BY loan_type ORDER BY 3 DESC""", f.params()).fetchall()
    for r in rows:
        r["par30"] = ratio(r["par30_amount"], r["outstanding"])
    return rows


def case_kpis(conn, f: Filters) -> dict:
    row = conn.execute("""
        WITH c AS (SELECT c.* FROM cases c JOIN loans l ON l.id = c.loan_id
                   WHERE %(loan_type)s::text IS NULL OR l.loan_type = %(loan_type)s),
        fu AS (SELECT f.status FROM follow_ups f JOIN c ON c.id = f.case_id
               WHERE f.scheduled_at::date BETWEEN %(start)s AND %(to)s),
        pr AS (SELECT p.status FROM commitments p JOIN c ON c.id = p.case_id
               WHERE p.promised_on BETWEEN %(start)s AND %(to)s)
        SELECT (SELECT COUNT(*) FROM c WHERE opened_on BETWEEN %(start)s AND %(to)s) AS opened,
               (SELECT COUNT(*) FROM c WHERE opened_on BETWEEN %(start)s AND %(to)s AND status = 'resolved') AS opened_resolved,
               (SELECT COUNT(*) FROM c WHERE status <> 'resolved') AS open_now,
               (SELECT ROUND(AVG(resolved_on - opened_on), 1) FROM c
                 WHERE resolved_on BETWEEN %(start)s AND %(to)s) AS resolution_days,
               (SELECT COUNT(*) FROM fu) AS followups, (SELECT COUNT(*) FROM fu WHERE status = 'completed') AS followups_done,
               (SELECT COUNT(*) FROM pr WHERE status = 'kept') AS kept, (SELECT COUNT(*) FROM pr WHERE status = 'broken') AS broken,
               (SELECT COALESCE(SUM(p.amount), 0) FROM payments p JOIN c ON c.id = p.case_id
                 JOIN installments i ON i.id = p.installment_id
                 WHERE p.agent_id IS NOT NULL AND p.paid_on > i.due_date
                   AND p.paid_on BETWEEN %(start)s AND %(to)s) AS agent_recovered
        """, f.params()).fetchone()
    row["resolution_rate"] = ratio(row["opened_resolved"], row["opened"])
    row["followup_rate"] = ratio(row["followups_done"], row["followups"])
    row["promise_kept_rate"] = ratio(row["kept"], row["kept"] + row["broken"])
    row["productivity"] = round(row["agent_recovered"] / row["followups_done"]) if row["followups_done"] else None
    return row


def agent_performance(conn, start: date, to: date) -> list[dict]:
    rows = conn.execute("""
        SELECT a.id, a.name, a.region, a.capacity,
          (SELECT COUNT(*) FROM cases c WHERE c.agent_id = a.id AND c.status <> 'resolved') AS open_cases,
          (SELECT COUNT(*) FROM cases c WHERE c.agent_id = a.id AND c.opened_on BETWEEN %(s)s AND %(t)s) AS assigned,
          (SELECT COUNT(*) FROM cases c WHERE c.agent_id = a.id AND c.opened_on BETWEEN %(s)s AND %(t)s
                                          AND c.status = 'resolved') AS resolved,
          (SELECT ROUND(AVG(c.resolved_on - c.opened_on), 1) FROM cases c WHERE c.agent_id = a.id
              AND c.resolved_on BETWEEN %(s)s AND %(t)s) AS resolution_days,
          (SELECT COUNT(*) FROM follow_ups f WHERE f.agent_id = a.id AND f.scheduled_at::date BETWEEN %(s)s AND %(t)s) AS followups,
          (SELECT COUNT(*) FROM follow_ups f WHERE f.agent_id = a.id AND f.scheduled_at::date BETWEEN %(s)s AND %(t)s
                                               AND f.status = 'completed') AS followups_done,
          (SELECT COUNT(*) FROM follow_ups f WHERE f.agent_id = a.id AND f.status = 'pending'
                                               AND f.scheduled_at::date < %(t)s) AS late_tasks,
          (SELECT COALESCE(SUM(p.amount), 0) FROM payments p JOIN installments i ON i.id = p.installment_id
            WHERE p.agent_id = a.id AND p.paid_on BETWEEN %(s)s AND %(t)s AND p.paid_on > i.due_date) AS recovered
        FROM agents a ORDER BY recovered DESC""", {"s": start, "t": to}).fetchall()
    for r in rows:
        r["resolution_rate"] = ratio(r["resolved"], r["assigned"])
        r["followup_rate"] = ratio(r["followups_done"], r["followups"])
        r["productivity"] = round(r["recovered"] / r["followups_done"]) if r["followups_done"] else None
        r["load"] = ratio(r["open_cases"], r["capacity"])
        r["flag"] = workload_flag(r["load"], r["followup_rate"])
    return rows


def workload_flag(load, followup_rate) -> str:
    """Bottleneck rule shown to managers. Kept simple on purpose."""
    if load is not None and load > 100:
        return "Over capacity"
    if followup_rate is not None and followup_rate < 80:
        return "Falling behind"
    return "On track"
