"""Borrower search, shared by the table and its CSV export."""
from app.config import AS_OF

SORTS = {"code": "b.id", "name": "b.name", "principal": "s.principal", "outstanding": "s.principal_outstanding",
         "overdue": "s.overdue_amount", "emi": "s.emi_amount", "dpd": "s.dpd"}


def search_borrowers(conn, user, search=None, loan_type=None, repayment_status=None, segment=None, bucket=None,
                     agent_id=None, sort="dpd", order="desc", limit=None, offset=0):
    where, params = ["TRUE"], {"d": AS_OF}

    def add(condition, **values):
        where.append(condition)
        params.update(values)

    if search:
        term = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        add("(b.code ILIKE %(q)s OR b.name ILIKE %(q)s OR b.city ILIKE %(q)s)", q=f"%{term}%")
    if loan_type:
        add("s.loan_type = %(loan_type)s", loan_type=loan_type)
    if repayment_status:
        add("s.repayment_status = %(status)s", status=repayment_status)
    if segment:
        add("s.segment = %(segment)s", segment=segment)
    if bucket:
        add("s.bucket = %(bucket)s AND s.repayment_status <> 'Closed'", bucket=bucket)
    if user["role"] == "agent":                 # agents only see borrowers whose open case is theirs
        agent_id = user["agent_id"]
    if agent_id:
        add("c.agent_id = %(agent)s", agent=agent_id)

    # `sort` and `order` are looked up, never pasted in from the request.
    direction = "ASC" if order == "asc" else "DESC"
    source = f"""FROM loan_snapshot(%(d)s) s JOIN borrowers b ON b.id = s.borrower_id
        LEFT JOIN cases c ON c.loan_id = s.loan_id AND c.status <> 'resolved'
        LEFT JOIN agents a ON a.id = c.agent_id WHERE {' AND '.join(where)}"""
    rows = conn.execute(f"""SELECT b.code, b.name, b.city, s.loan_type, s.principal, s.principal_outstanding AS outstanding,
            s.emi_amount AS emi, s.overdue_amount AS overdue, s.dpd, s.bucket, s.repayment_status, s.segment,
            a.name AS agent, c.id AS case_id, c.status AS case_status
        {source} ORDER BY {SORTS.get(sort, 's.dpd')} {direction}, b.id LIMIT %(limit)s OFFSET %(offset)s""",
        {**params, "limit": limit, "offset": offset}).fetchall()
    total = conn.execute(f"SELECT COUNT(*) AS n {source}", params).fetchone()["n"]
    return rows, total
