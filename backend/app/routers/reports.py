"""CSV downloads. Each report calls the same function as its screen, so the numbers always match."""
import pandas as pd
from fastapi import APIRouter, Depends, Response

from app.auth import current_user, manager_only
from app.db import get_db
from app.filters import report_filters
from app.routers.borrowers import borrower_filters
from app.services import cases, metrics
from app.services.borrowers import search_borrowers

router = APIRouter(prefix="/api/reports", tags=["reports"])


def csv(rows: list[dict], name: str) -> Response:
    # utf-8-sig lets Excel read the rupee sign correctly
    return Response(pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="repayatlas-{name}.csv"'})


@router.get("/borrowers.csv")
def borrowers(filters: dict = Depends(borrower_filters), user=Depends(current_user), db=Depends(get_db)):
    return csv(search_borrowers(db, user, **filters)[0], "borrowers")


@router.get("/cases.csv")
def case_report(user=Depends(current_user), db=Depends(get_db)):
    return csv(cases.list_cases(db, user, queue="all")[0], "cases")


@router.get("/agents.csv")
def agent_report(f: metrics.Filters = Depends(report_filters), user=Depends(manager_only), db=Depends(get_db)):
    return csv(metrics.agent_performance(db, f.start, f.to), "agents")


@router.get("/monthly.csv")
def monthly(f: metrics.Filters = Depends(report_filters), user=Depends(manager_only), db=Depends(get_db)):
    return csv(metrics.monthly_trend(db, f), "monthly-trend")


@router.get("/kpis.csv")
def kpis(f: metrics.Filters = Depends(report_filters), user=Depends(manager_only), db=Depends(get_db)):
    values = {**metrics.portfolio_kpis(db, f), **metrics.case_kpis(db, f)}
    rows = [{"kpi": label, "value": values[key], "how_it_is_calculated": formula, "from": f.start, "to": f.to}
            for key, (label, formula) in metrics.KPI_DEFINITIONS.items() if key in values]
    return csv(rows, "kpis")
