"""Case list and case detail queries."""
from app.config import AS_OF

# High / Medium / Low. Simple enough to explain to an agent in one sentence.
PRIORITY = """CASE WHEN s.dpd > 60 OR s.overdue_amount >= 50000 THEN 'High'
                   WHEN s.dpd > 30 OR s.overdue_amount >= 15000 THEN 'Medium' ELSE 'Low' END"""
BASE = f"""FROM cases c JOIN loan_snapshot(%(d)s) s ON s.loan_id = c.loan_id JOIN borrowers b ON b.id = s.borrower_id
    LEFT JOIN agents a ON a.id = c.agent_id
    LEFT JOIN LATERAL (SELECT channel, scheduled_at FROM follow_ups f
                       WHERE f.case_id = c.id AND f.status = 'pending' ORDER BY scheduled_at LIMIT 1) next ON TRUE"""
COLUMNS = f"""c.id, c.status, c.opened_on, c.resolved_on, c.agent_id, a.name AS agent, b.code, b.name, s.loan_type,
    s.dpd, s.overdue_amount AS overdue, s.segment, {PRIORITY} AS priority,
    next.channel AS next_channel, next.scheduled_at AS next_at, next.scheduled_at::date < %(d)s AS next_late"""
QUEUES = {
    "open":       "c.status <> 'resolved'",
    "unassigned": "c.status = 'new'",
    "late":       "c.status <> 'resolved' AND next.scheduled_at::date < %(d)s",
    "today":      "c.status <> 'resolved' AND next.scheduled_at::date = %(d)s",
    "all":        "TRUE",
}


def _scope(user, agent_id=None):
    agent = user["agent_id"] if user["role"] == "agent" else agent_id
    return (" AND c.agent_id = %(agent)s" if agent else ""), {"d": AS_OF, "agent": agent}


def list_cases(conn, user, queue="open", status=None, agent_id=None, priority=None, search=None, limit=None, offset=0):
    scope, params = _scope(user, agent_id)
    where = ("TRUE" if status else QUEUES[queue]) + scope
    if status:
        where += " AND c.status = %(status)s"
        params["status"] = status
    if priority:
        where += f" AND {PRIORITY} = %(priority)s"
        params["priority"] = priority
    if search:
        term = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        where += " AND (b.name ILIKE %(q)s OR b.code ILIKE %(q)s OR 'CS-' || c.id ILIKE %(q)s)"
        params["q"] = f"%{term}%"
    rows = conn.execute(f"""SELECT {COLUMNS} {BASE} WHERE {where}
        ORDER BY (c.status = 'resolved'), c.resolved_on DESC, s.dpd DESC, s.overdue_amount DESC, c.id LIMIT %(limit)s OFFSET %(offset)s""",
        {**params, "limit": limit, "offset": offset}).fetchall()
    total = conn.execute(f"SELECT COUNT(*) AS n {BASE} WHERE {where}", params).fetchone()["n"]
    return rows, total


def summary(conn, user):
    """Counts for the stage strip and the work queues."""
    scope, params = _scope(user)
    stages = conn.execute(f"""SELECT c.status, COUNT(*) AS n,
            COALESCE(SUM(s.overdue_amount) FILTER (WHERE c.status <> 'resolved'), 0) AS overdue {BASE} WHERE TRUE{scope} GROUP BY 1""", params).fetchall()
    queues = {q: conn.execute(f"SELECT COUNT(*) AS n {BASE} WHERE {cond}{scope}", params).fetchone()["n"] for q, cond in QUEUES.items()}
    wait = conn.execute(f"""SELECT MAX(%(d)s - c.opened_on) AS days, SUM(s.overdue_amount) AS overdue
                            {BASE} WHERE c.status = 'new'{scope}""", params).fetchone()
    return {"stages": {r["status"]: {"cases": r["n"], "overdue": r["overdue"]} for r in stages}, "queues": queues,
            "oldest_wait": wait["days"] or 0, "unassigned_overdue": wait["overdue"] or 0}


def case_detail(conn, case_id):
    case = conn.execute(f"""SELECT {COLUMNS}, c.assigned_on, c.opened_dpd, c.opened_overdue, b.phone, b.city, s.emi_amount AS emi
                            {BASE} WHERE c.id = %(id)s""", {"d": AS_OF, "id": case_id}).fetchone()

    def rows(sql):
        return conn.execute(sql, (case_id,)).fetchall()

    return {
        "case": case,
        "follow_ups": rows("""SELECT f.*, a.name AS agent FROM follow_ups f JOIN agents a ON a.id = f.agent_id
                              WHERE case_id = %s ORDER BY scheduled_at DESC, f.id DESC"""),
        "commitments": rows("SELECT * FROM commitments WHERE case_id = %s ORDER BY id DESC"),
        "events": rows("SELECT * FROM case_events WHERE case_id = %s ORDER BY id DESC"),
        "recovered": rows("""SELECT COALESCE(SUM(p.amount), 0) AS n FROM payments p JOIN installments i ON i.id = p.installment_id
                             WHERE p.case_id = %s AND p.paid_on > i.due_date""")[0]["n"],
    }
