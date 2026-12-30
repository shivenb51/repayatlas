from fastapi import APIRouter, Depends

from app.auth import manager_only
from app.db import get_db
from app.filters import report_filters
from app.services import metrics

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"], dependencies=[Depends(manager_only)])


@router.get("")
def dashboard(f: metrics.Filters = Depends(report_filters), db=Depends(get_db)):
    previous = f.previous()
    return {
        "kpis": metrics.portfolio_kpis(db, f),
        "previous": metrics.portfolio_kpis(db, previous) if previous else None,
        "previous_period": [previous.start, previous.to] if previous else None,
        "ageing": metrics.ageing(db, f),
        "trend": metrics.monthly_trend(db, f),
        "loan_types": metrics.by_loan_type(db, f),
    }
