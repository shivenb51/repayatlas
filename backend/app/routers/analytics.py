from fastapi import APIRouter, Depends

from app.auth import manager_only
from app.db import get_db
from app.filters import report_filters
from app.services import analytics, cases, metrics

router = APIRouter(prefix="/api", tags=["analytics"], dependencies=[Depends(manager_only)])


@router.get("/agents/performance")
def agents(f: metrics.Filters = Depends(report_filters), user=Depends(manager_only), db=Depends(get_db)):
    queues = cases.summary(db, user)
    return {"agents": metrics.agent_performance(db, f.start, f.to), "queues": queues["queues"], "oldest_wait": queues["oldest_wait"]}


@router.get("/analytics")
def product_analytics(f: metrics.Filters = Depends(report_filters), user=Depends(manager_only), db=Depends(get_db)):
    frames = analytics.load_frames(db, f)
    kpis, case_kpis = metrics.portfolio_kpis(db, f), metrics.case_kpis(db, f)
    funnel, channels = analytics.funnel(frames), analytics.followup_effectiveness(frames)
    trend, agent_rows = metrics.monthly_trend(db, f), metrics.agent_performance(db, f.start, f.to)
    queue = cases.summary(db, user)
    queue["unassigned"] = queue["queues"]["unassigned"]
    return {
        "kpis": {**kpis, **case_kpis}, "trend": trend, "funnel": funnel, "channels": channels,
        "segments": analytics.segment_summary(db, f), "completion": analytics.completion_by_type(db, f),
        "agents": agent_rows,
        "observations": analytics.observations(kpis, case_kpis, funnel, channels, agent_rows, trend, queue),
    }
