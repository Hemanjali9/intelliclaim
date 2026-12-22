from typing import Optional
from pydantic import BaseModel, Field


class FinanceApproveSchema(BaseModel):
    reviewer: str = "Anita (Finance Executive)"
    approval_level: str = Field(default="final", description="manager | finance_head | final")
    approver_name: Optional[str] = None
    reference_code: Optional[str] = None
    notes: Optional[str] = None


class FinanceRejectSchema(BaseModel):
    reviewer: str = "Anita (Finance Executive)"
    reason: str = Field(..., min_length=3)
    notes: Optional[str] = None


class FinanceRequestInfoSchema(BaseModel):
    reviewer: str = "Anita (Finance Executive)"
    message: str = Field(..., min_length=3)


class FinanceNoteSchema(BaseModel):
    reviewer: str = "Anita (Finance Executive)"
    note: str = Field(..., min_length=1)
