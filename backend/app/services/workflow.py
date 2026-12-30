"""Rules for moving a collections case from overdue payment to resolution.

  new -> assigned -> contacted -> promised -> resolved
                         ^           |
                         +-- broken -+        (escalated can happen from any open step)

A case resolves only when every overdue EMI is paid. Nobody can close it by hand while money is owed.
"""
from datetime import datetime

from fastapi import HTTPException

from app.config import AS_OF
from app.money import inr

ALLOWED = {                                     # manual status changes; the other steps happen through actions
    "assigned":  {"escalated"},
    "contacted": {"escalated"},
    "promised":  {"escalated"},
    "escalated": {"contacted"},
}


def log(conn, case_id, kind, detail, user):
    conn.execute("INSERT INTO case_events (case_id, event_on, kind, detail, actor) VALUES (%s,%s,%s,%s,%s)",
                 (case_id, AS_OF, kind, detail, user["name"]))


def get_case(conn, case_id: int, user: dict, for_update=False) -> dict:
    case = conn.execute(f"SELECT * FROM cases WHERE id = %s {'FOR UPDATE' if for_update else ''}", (case_id,)).fetchone()
    # An agent who asks for somebody else's case gets the same answer as for one that does not exist.
    if case is None or (user["role"] == "agent" and case["agent_id"] != user["agent_id"]):
        raise HTTPException(404, "Case not found")
    return case


def open_case_or_fail(conn, case_id, user, needs_agent=True) -> dict:
    case = get_case(conn, case_id, user, for_update=True)
    if case["status"] == "resolved":
        raise HTTPException(409, "This case is already resolved")
    if needs_agent and case["agent_id"] is None:
        raise HTTPException(409, "Assign an agent before working on this case")
    return case


def overdue_amount(conn, loan_id: int) -> float:
    return conn.execute("SELECT overdue_amount FROM loan_snapshot(%s) WHERE loan_id = %s", (AS_OF, loan_id)).fetchone()["overdue_amount"]


def create_case(conn, borrower_code: str, user) -> int:
    loan = conn.execute("""SELECT s.* FROM loan_snapshot(%s) s JOIN borrowers b ON b.id = s.borrower_id
                           WHERE b.code = %s""", (AS_OF, borrower_code)).fetchone()
    if loan is None:
        raise HTTPException(404, "Borrower not found")
    if loan["dpd"] == 0:
        raise HTTPException(409, "This borrower has no overdue EMI, so there is nothing to collect")
    if conn.execute("SELECT 1 FROM cases WHERE loan_id = %s AND status <> 'resolved'", (loan["loan_id"],)).fetchone():
        raise HTTPException(409, "This borrower already has an open case")
    case_id = conn.execute("""INSERT INTO cases (loan_id, status, opened_on, opened_dpd, opened_overdue)
                              VALUES (%s, 'new', %s, %s, %s) RETURNING id""",
                           (loan["loan_id"], AS_OF, loan["dpd"], loan["overdue_amount"])).fetchone()["id"]
    log(conn, case_id, "opened", f"Case opened at {loan['dpd']} days past due, {inr(loan['overdue_amount'])} overdue", user)
    return case_id


def assign(conn, case_id: int, agent_id: int, user):
    case = open_case_or_fail(conn, case_id, user, needs_agent=False)
    agent = conn.execute("SELECT name FROM agents WHERE id = %s", (agent_id,)).fetchone()
    if agent is None:
        raise HTTPException(404, "Agent not found")
    if case["agent_id"] == agent_id:
        raise HTTPException(409, f"{agent['name']} already owns this case")
    conn.execute("""UPDATE cases SET agent_id = %s, assigned_on = %s,
                    status = CASE WHEN status = 'new' THEN 'assigned' ELSE status END WHERE id = %s""",
                 (agent_id, AS_OF, case_id))
    conn.execute("UPDATE follow_ups SET agent_id = %s WHERE case_id = %s AND status = 'pending'", (agent_id, case_id))
    log(conn, case_id, "assigned", f"{'Reassigned' if case['agent_id'] else 'Assigned'} to {agent['name']}", user)


def schedule_follow_up(conn, case_id: int, channel: str, scheduled_at: datetime, notes: str, user):
    case = open_case_or_fail(conn, case_id, user)
    if scheduled_at.date() < AS_OF:
        raise HTTPException(422, "Choose today or a later date")
    if conn.execute("SELECT 1 FROM follow_ups WHERE case_id = %s AND status = 'pending'", (case_id,)).fetchone():
        raise HTTPException(409, "Complete the pending follow-up before scheduling another")
    conn.execute("INSERT INTO follow_ups (case_id, agent_id, channel, scheduled_at, notes) VALUES (%s,%s,%s,%s,%s)",
                 (case_id, case["agent_id"], channel, scheduled_at, notes))
    log(conn, case_id, "scheduled", f"{channel} scheduled for {scheduled_at:%d %b %Y, %H:%M}", user)


def complete_follow_up(conn, follow_up_id: int, outcome: str, notes: str, user) -> int:
    task = conn.execute("SELECT * FROM follow_ups WHERE id = %s", (follow_up_id,)).fetchone()
    if task is None:
        raise HTTPException(404, "Follow-up not found")
    case = open_case_or_fail(conn, task["case_id"], user)
    if task["status"] != "pending":
        raise HTTPException(409, "This follow-up is already closed")
    conn.execute("UPDATE follow_ups SET status = 'completed', outcome = %s, notes = %s, completed_on = %s WHERE id = %s",
                 (outcome, notes, AS_OF, follow_up_id))
    if outcome != "no_answer" and case["status"] == "assigned":
        conn.execute("UPDATE cases SET status = 'contacted' WHERE id = %s", (case["id"],))
    label = {"no_answer": "no response", "spoke": "spoke with borrower", "refused": "borrower refused or disputed"}[outcome]
    log(conn, case["id"], "follow_up", f"{task['channel']}: {label}" + (f". {notes}" if notes else ""), user)
    return case["id"]


def record_commitment(conn, case_id: int, amount: float, due_on, user):
    case = open_case_or_fail(conn, case_id, user)
    if due_on < AS_OF:
        raise HTTPException(422, "The promised date cannot be in the past")
    if (due_on - AS_OF).days > 30:
        raise HTTPException(422, "Choose a promised date within the next 30 days")
    owed = overdue_amount(conn, case["loan_id"])
    if amount > owed:
        raise HTTPException(422, f"The promise cannot be more than the {inr(owed)} overdue")
    if conn.execute("SELECT 1 FROM commitments WHERE case_id = %s AND status = 'open'", (case_id,)).fetchone():
        raise HTTPException(409, "There is already an open promise on this case")
    # A promise means the borrower was reached, so close the pending follow-up with that result.
    conn.execute("""UPDATE follow_ups SET status = 'completed', outcome = 'promise_to_pay', completed_on = %s
                    WHERE case_id = %s AND status = 'pending'""", (AS_OF, case_id))
    conn.execute("INSERT INTO commitments (case_id, agent_id, amount, promised_on, due_on) VALUES (%s,%s,%s,%s,%s)",
                 (case_id, case["agent_id"], amount, AS_OF, due_on))
    conn.execute("UPDATE cases SET status = 'promised' WHERE id = %s", (case_id,))
    log(conn, case_id, "promised", f"Promised {inr(amount)} by {due_on:%d %b %Y}", user)


def record_payment(conn, case_id: int, amount: float, mode: str, user) -> dict:
    """Simulated payment. Clears the oldest EMI first and resolves the case when nothing is overdue."""
    case = open_case_or_fail(conn, case_id, user)
    owed = overdue_amount(conn, case["loan_id"])
    if amount > owed:
        raise HTTPException(422, f"Only {inr(owed)} is overdue. Enter that amount or less")
    unpaid = conn.execute("""SELECT i.id, i.amount_due - COALESCE(SUM(p.amount), 0) AS balance
        FROM installments i LEFT JOIN payments p ON p.installment_id = i.id
        WHERE i.loan_id = %s AND i.due_date < %s GROUP BY i.id
        HAVING i.amount_due > COALESCE(SUM(p.amount), 0) ORDER BY i.due_date""", (case["loan_id"], AS_OF)).fetchall()
    receipt = conn.execute("SELECT 'RC-' || LPAD((MAX(SUBSTRING(receipt_no FROM 4)::int) + 1)::text, 6, '0') AS r FROM payments").fetchone()["r"]
    left = amount
    for emi in unpaid:
        if left <= 0:
            break
        used = min(left, emi["balance"])
        conn.execute("""INSERT INTO payments (receipt_no, loan_id, installment_id, case_id, agent_id, amount, paid_on, mode)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                     (receipt, case["loan_id"], emi["id"], case_id, case["agent_id"], used, AS_OF, mode))
        left -= used
    log(conn, case_id, "payment", f"Simulated payment of {inr(amount)} by {mode}", user)

    promise = conn.execute("SELECT * FROM commitments WHERE case_id = %s AND status = 'open'", (case_id,)).fetchone()
    cleared = overdue_amount(conn, case["loan_id"]) == 0
    if promise:
        since = conn.execute("SELECT SUM(amount) AS paid FROM payments WHERE case_id = %s AND paid_on >= %s",
                             (case_id, promise["promised_on"])).fetchone()["paid"]
        if cleared or since >= promise["amount"]:
            conn.execute("UPDATE commitments SET status = 'kept' WHERE id = %s", (promise["id"],))
            if not cleared:
                conn.execute("UPDATE cases SET status = 'contacted' WHERE id = %s", (case_id,))
    if cleared:
        conn.execute("DELETE FROM follow_ups WHERE case_id = %s AND status = 'pending'", (case_id,))
        conn.execute("UPDATE cases SET status = 'resolved', resolved_on = %s WHERE id = %s", (AS_OF, case_id))
        log(conn, case_id, "resolved", "All overdue EMIs cleared", user)
    return {"receipt_no": receipt, "resolved": cleared}


def change_status(conn, case_id: int, status: str, reason: str, user):
    case = open_case_or_fail(conn, case_id, user)
    if status == "resolved":
        raise HTTPException(409, f"{inr(overdue_amount(conn, case['loan_id']))} is still overdue. Record the payment to resolve the case")
    if status not in ALLOWED.get(case["status"], set()):
        raise HTTPException(409, f"A case cannot move from {case['status']} to {status}")
    if status == "contacted" and conn.execute("SELECT 1 FROM commitments WHERE case_id = %s AND status = 'open'", (case_id,)).fetchone():
        status = "promised"                       # returning from escalation with a live promise
    conn.execute("UPDATE cases SET status = %s WHERE id = %s", (status, case_id))
    log(conn, case_id, "escalated" if status == "escalated" else "de-escalated",
        f"{'Escalated' if status == 'escalated' else 'Returned to agent'}: {reason}", user)
