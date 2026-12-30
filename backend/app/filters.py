"""Shared query-string filters for the dashboard, analytics and reports."""
from datetime import date
from typing import Literal

from fastapi import HTTPException, Query

from app.config import AS_OF, DATA_START
from app.services.metrics import Filters

LoanType = Literal["Personal loan", "Two-wheeler loan", "Consumer durable loan", "Business loan"]
RepaymentStatus = Literal["Current", "Overdue", "NPA", "Closed"]


def report_filters(start: date = Query(date(2026, 7, 1), alias="from"), to: date = AS_OF,
                   loan_type: LoanType | None = None, repayment_status: RepaymentStatus | None = None) -> Filters:
    if start > to:
        raise HTTPException(422, "The start date must be on or before the end date")
    if start < DATA_START or to > AS_OF:
        raise HTTPException(422, f"Choose dates between {DATA_START} and {AS_OF}")
    return Filters(start, to, loan_type, repayment_status)
