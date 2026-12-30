"""Request bodies. Pydantic rejects bad input before it reaches the workflow rules."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.config import CONTACT_END_HOUR, CONTACT_START_HOUR


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=1, max_length=120)


class NewCase(BaseModel):
    borrower_code: str = Field(pattern=r"^BR-\d+$")


class Assign(BaseModel):
    agent_id: int


class FollowUp(BaseModel):
    channel: Literal["Call", "WhatsApp", "SMS", "Field visit"]
    scheduled_at: datetime
    notes: str = Field(default="", max_length=300)

    @field_validator("scheduled_at")
    @classmethod
    def inside_contact_window(cls, value: datetime):
        value = value.replace(tzinfo=None)
        minutes = value.hour * 60 + value.minute
        if not CONTACT_START_HOUR * 60 <= minutes <= CONTACT_END_HOUR * 60:
            raise ValueError("Borrowers may only be contacted between 08:00 and 19:00")
        return value


class FollowUpResult(BaseModel):
    outcome: Literal["no_answer", "spoke", "refused"]       # a promise is recorded through /commitments
    notes: str = Field(default="", max_length=300)


class Commitment(BaseModel):
    amount: int = Field(gt=0)
    due_on: date


class Payment(BaseModel):
    amount: int = Field(gt=0)
    mode: Literal["UPI", "Net banking", "Debit card", "Cash at branch", "Auto-debit"] = "UPI"


class StatusChange(BaseModel):
    status: Literal["contacted", "escalated", "resolved"]
    reason: str = Field(min_length=3, max_length=200)
