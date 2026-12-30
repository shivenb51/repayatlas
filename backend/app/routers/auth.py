from fastapi import APIRouter, Depends, HTTPException

from app.auth import create_token, current_user, verify_password
from app.config import AS_OF, CONTACT_END_HOUR, CONTACT_START_HOUR, DATA_START
from app.db import get_db
from app.schemas import Login
from app.services.metrics import BUCKETS, KPI_DEFINITIONS, SEGMENTS

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/login")
def login(body: Login, db=Depends(get_db)):
    user = db.execute("SELECT * FROM users WHERE email = %s", (body.email.strip().lower(),)).fetchone()
    if user is None or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(401, "Email or password is incorrect")
    return {"token": create_token(user), "user": {k: user[k] for k in ("name", "email", "role", "agent_id")}}


@router.get("/meta")
def meta(user=Depends(current_user), db=Depends(get_db)):
    """Everything the frontend needs once: business date, filter options and KPI definitions."""
    return {
        "as_of": AS_OF, "data_start": DATA_START, "contact_hours": [CONTACT_START_HOUR, CONTACT_END_HOUR],
        "loan_types": [r["loan_type"] for r in db.execute("SELECT DISTINCT loan_type FROM loans ORDER BY 1")],
        "buckets": BUCKETS, "segments": {k: {"rule": v[0], "action": v[1]} for k, v in SEGMENTS.items()},
        "kpis": {k: {"label": v[0], "formula": v[1]} for k, v in KPI_DEFINITIONS.items()},
        "agents": db.execute("""SELECT a.id, a.name, a.region, a.capacity,
              COUNT(c.id) FILTER (WHERE c.status <> 'resolved') AS open_cases
            FROM agents a LEFT JOIN cases c ON c.agent_id = a.id GROUP BY a.id ORDER BY a.name""").fetchall()
            if user["role"] == "manager" else [],
    }
