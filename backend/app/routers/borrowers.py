from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from app.auth import current_user
from app.config import AS_OF
from app.db import get_db
from app.filters import LoanType, RepaymentStatus
from app.services.borrowers import search_borrowers

router = APIRouter(prefix="/api/borrowers", tags=["borrowers"])
Segment = Literal["Reliable", "Irregular", "Early overdue", "At risk", "Critical", "Closed"]
Bucket = Literal["Current", "1-30", "31-60", "61-90", "90+"]
Sort = Literal["code", "name", "principal", "outstanding", "overdue", "emi", "dpd"]


def borrower_filters(search: str | None = Query(None, max_length=80), loan_type: LoanType | None = None,
                     repayment_status: RepaymentStatus | None = None, segment: Segment | None = None,
                     bucket: Bucket | None = None, agent_id: int | None = None, sort: Sort = "dpd",
                     order: Literal["asc", "desc"] = "desc") -> dict:
    return dict(search=search, loan_type=loan_type, repayment_status=repayment_status, segment=segment,
                bucket=bucket, agent_id=agent_id, sort=sort, order=order)


@router.get("")
def list_borrowers(filters: dict = Depends(borrower_filters), page: int = Query(1, ge=1), page_size: int = Query(15, ge=1, le=100),
                   user=Depends(current_user), db=Depends(get_db)):
    rows, total = search_borrowers(db, user, **filters, limit=page_size, offset=(page - 1) * page_size)
    return {"rows": rows, "total": total, "page": page, "pages": max(1, -(-total // page_size))}


@router.get("/{code}")
def borrower_profile(code: str, user=Depends(current_user), db=Depends(get_db)):
    borrower = db.execute("""SELECT b.*, l.id AS loan_id, l.annual_rate, l.tenure_months, l.disbursed_on,
            s.loan_type, s.principal, s.emi_amount AS emi, s.principal_outstanding AS outstanding,
            s.overdue_amount AS overdue, s.dpd, s.late_last_6, s.bucket, s.repayment_status, s.segment
        FROM borrowers b JOIN loans l ON l.borrower_id = b.id JOIN loan_snapshot(%s) s ON s.loan_id = l.id
        WHERE b.code = %s""", (AS_OF, code)).fetchone()
    cases = db.execute("""SELECT c.id, c.status, c.opened_on, c.resolved_on, c.opened_overdue, c.agent_id, a.name AS agent
        FROM cases c LEFT JOIN agents a ON a.id = c.agent_id WHERE c.loan_id = %s ORDER BY c.id DESC""",
        (borrower["loan_id"],)).fetchall() if borrower else []
    if borrower is None or (user["role"] == "agent" and not any(c["agent_id"] == user["agent_id"] for c in cases)):
        raise HTTPException(404, "Borrower not found")
    installments = db.execute("""SELECT i.number, i.due_date, i.amount_due, COALESCE(SUM(p.amount), 0) AS paid,
            MAX(p.paid_on) AS last_paid, STRING_AGG(DISTINCT p.mode, ', ') AS mode,
            CASE WHEN COALESCE(SUM(p.amount), 0) >= i.amount_due AND MAX(p.paid_on) <= i.due_date THEN 'On time'
                 WHEN COALESCE(SUM(p.amount), 0) >= i.amount_due THEN 'Late'
                 WHEN i.due_date >= %(d)s THEN 'Upcoming'
                 WHEN COALESCE(SUM(p.amount), 0) > 0 THEN 'Part paid' ELSE 'Unpaid' END AS status,
            CASE WHEN COALESCE(SUM(p.amount), 0) >= i.amount_due THEN GREATEST(MAX(p.paid_on) - i.due_date, 0)
                 WHEN i.due_date < %(d)s THEN %(d)s - i.due_date ELSE 0 END AS days_late
        FROM installments i LEFT JOIN payments p ON p.installment_id = i.id
        WHERE i.loan_id = %(loan)s GROUP BY i.id ORDER BY i.number""", {"d": AS_OF, "loan": borrower["loan_id"]}).fetchall()
    return {"borrower": borrower, "cases": cases, "installments": installments}
