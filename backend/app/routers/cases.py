from typing import Literal

from fastapi import APIRouter, Depends, Query

from app import schemas
from app.auth import current_user, manager_only
from app.db import get_db
from app.services import cases, workflow

router = APIRouter(prefix="/api", tags=["cases"])
Status = Literal["new", "assigned", "contacted", "promised", "escalated", "resolved"]


@router.get("/cases")
def list_cases(queue: Literal["open", "unassigned", "late", "today", "all"] = "open", status: Status | None = None,
               agent_id: int | None = None, priority: Literal["High", "Medium", "Low"] | None = None,
               search: str | None = Query(None, max_length=80), page: int = Query(1, ge=1), page_size: int = Query(15, ge=1, le=100),
               user=Depends(current_user), db=Depends(get_db)):
    rows, total = cases.list_cases(db, user, queue, status, agent_id, priority, search, page_size, (page - 1) * page_size)
    return {"rows": rows, "total": total, "page": page, "pages": max(1, -(-total // page_size))}


@router.get("/cases/summary")
def summary(user=Depends(current_user), db=Depends(get_db)):
    return cases.summary(db, user)


@router.post("/cases", status_code=201)
def open_case(body: schemas.NewCase, user=Depends(manager_only), db=Depends(get_db)):
    return cases.case_detail(db, workflow.create_case(db, body.borrower_code, user))


@router.get("/cases/{case_id}")
def detail(case_id: int, user=Depends(current_user), db=Depends(get_db)):
    workflow.get_case(db, case_id, user)
    return cases.case_detail(db, case_id)


@router.post("/cases/{case_id}/assign")
def assign(case_id: int, body: schemas.Assign, user=Depends(manager_only), db=Depends(get_db)):
    workflow.assign(db, case_id, body.agent_id, user)
    return cases.case_detail(db, case_id)


@router.post("/cases/{case_id}/follow-ups", status_code=201)
def schedule(case_id: int, body: schemas.FollowUp, user=Depends(current_user), db=Depends(get_db)):
    workflow.schedule_follow_up(db, case_id, body.channel, body.scheduled_at, body.notes, user)
    return cases.case_detail(db, case_id)


@router.post("/follow-ups/{follow_up_id}/complete")
def complete(follow_up_id: int, body: schemas.FollowUpResult, user=Depends(current_user), db=Depends(get_db)):
    return cases.case_detail(db, workflow.complete_follow_up(db, follow_up_id, body.outcome, body.notes, user))


@router.post("/cases/{case_id}/commitments", status_code=201)
def promise(case_id: int, body: schemas.Commitment, user=Depends(current_user), db=Depends(get_db)):
    workflow.record_commitment(db, case_id, body.amount, body.due_on, user)
    return cases.case_detail(db, case_id)


@router.post("/cases/{case_id}/payments", status_code=201)
def pay(case_id: int, body: schemas.Payment, user=Depends(current_user), db=Depends(get_db)):
    receipt = workflow.record_payment(db, case_id, body.amount, body.mode, user)
    return {**cases.case_detail(db, case_id), "receipt": receipt}


@router.post("/cases/{case_id}/status")
def change_status(case_id: int, body: schemas.StatusChange, user=Depends(current_user), db=Depends(get_db)):
    workflow.change_status(db, case_id, body.status, body.reason, user)
    return cases.case_detail(db, case_id)
