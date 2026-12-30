"""RepayAtlas API. Run with:  uvicorn app.main:app --reload   Docs: http://localhost:8000/docs"""
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import CORS_ORIGINS
from app.db import pool, roll_forward
from app.routers import analytics, auth, borrowers, cases, dashboard, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open(wait=True)
    with pool.connection() as conn:
        roll_forward(conn)
    yield
    pool.close()


app = FastAPI(title="RepayAtlas API", description="Loan collections and recovery. Synthetic data only.", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"],
                   expose_headers=["Content-Disposition"])


@app.exception_handler(RequestValidationError)
def invalid_input(request: Request, exc: RequestValidationError):
    """Turns Pydantic's error list into one readable sentence."""
    error = exc.errors()[0]
    field = str(error["loc"][-1]).replace("_", " ")
    message = error["msg"].removeprefix("Value error, ")
    return JSONResponse({"detail": message if error["type"] == "value_error" else f"{field}: {message}"}, status_code=422)


@app.exception_handler(psycopg.OperationalError)
def database_down(request: Request, exc: psycopg.OperationalError):
    return JSONResponse({"detail": "The database is not reachable. Check that PostgreSQL is running"}, status_code=503)


@app.get("/api/health", tags=["health"])
def health():
    with pool.connection() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}


for module in (auth, dashboard, borrowers, cases, analytics, reports):
    app.include_router(module.router)
