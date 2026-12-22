from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, Field


class LineItemInput(BaseModel):
    receipt_id: Optional[int] = None
    description: str
    category: str
    quantity: int = 1
    unit_price: Optional[Decimal] = None
    amount_before_gst: Optional[Decimal] = None
    gst_amount: Optional[Decimal] = Decimal("0.00")
    total_amount: Decimal
    expense_date: Optional[str] = None
    city: Optional[str] = None
    is_breakfast: bool = False
    is_prohibited: bool = False
    has_receipt: bool = True


class ClaimCreateSchema(BaseModel):
    employee_id: str
    submission_date: Optional[str] = None
    expense_date: Optional[str] = None
    city: Optional[str] = None
    category: Optional[str] = None
    trip_project_code: Optional[str] = None
    business_purpose: Optional[str] = None
    employee_note: Optional[str] = None
    trip_nights: Optional[int] = None
    receipt_ids: List[int] = Field(default_factory=list)
    line_items: List[LineItemInput] = Field(default_factory=list)
    claimed_amount: Optional[Decimal] = None
    is_synthetic: bool = False


class ClaimUpdateSchema(BaseModel):
    expense_date: Optional[str] = None
    city: Optional[str] = None
    category: Optional[str] = None
    trip_project_code: Optional[str] = None
    business_purpose: Optional[str] = None
    employee_note: Optional[str] = None
    trip_nights: Optional[int] = None
    line_items: Optional[List[LineItemInput]] = None
    claimed_amount: Optional[Decimal] = None
