from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class ExtractedLineItem(BaseModel):
    description: str = Field(..., description="Description of the item or service")
    category: str = Field(
        default="Other",
        description="One of: Hotel, Meals, Client Meals, Local Travel, Intercity Travel, Laundry, Not Reimbursable, Other",
    )
    quantity: int = Field(default=1, ge=1)
    unit_price: Optional[Decimal] = None
    amount_before_gst: Optional[Decimal] = None
    gst_amount: Optional[Decimal] = None
    total_amount: Optional[Decimal] = None
    is_breakfast: bool = False
    is_prohibited: bool = False

    @field_validator("unit_price", "amount_before_gst", "gst_amount", "total_amount", mode="before")
    @classmethod
    def coerce_item_decimal(cls, v):
        if v is None or v == "":
            return None
        try:
            cleaned = str(v).replace(",", "").replace("₹", "").replace("Rs.", "").replace("INR", "").strip()
            return Decimal(cleaned) if cleaned else None
        except Exception:
            return None

    @field_validator("quantity", mode="before")
    @classmethod
    def coerce_qty(cls, v):
        try:
            q = int(float(str(v)))
            return q if q >= 1 else 1
        except Exception:
            return 1


class ReceiptExtractionSchema(BaseModel):
    vendor_name: Optional[str] = None
    bill_number: Optional[str] = None
    receipt_date: Optional[str] = Field(default=None, description="ISO YYYY-MM-DD if known")
    receipt_time: Optional[str] = None
    total_amount: Optional[Decimal] = None
    amount_before_gst: Optional[Decimal] = None
    gst_amount: Optional[Decimal] = None
    currency: str = "INR"
    expense_category: Optional[str] = None
    payment_method: Optional[str] = None
    employee_name: Optional[str] = None
    company_gstin: Optional[str] = None
    vendor_gstin: Optional[str] = None
    city: Optional[str] = None
    hotel_name: Optional[str] = None
    num_nights: Optional[int] = None
    breakfast_included: bool = False
    attendees: List[str] = Field(default_factory=list)
    flight_class: Optional[str] = None
    train_class: Optional[str] = None
    prior_approval_ref: Optional[str] = None
    amount_in_words: Optional[str] = None
    business_purpose: Optional[str] = None
    extraction_confidence: Optional[float] = None
    line_items: List[ExtractedLineItem] = Field(default_factory=list)
    missing_fields: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

    @field_validator("total_amount", "amount_before_gst", "gst_amount", mode="before")
    @classmethod
    def coerce_decimal(cls, v):
        if v is None or v == "":
            return None
        try:
            cleaned = str(v).replace(",", "").replace("₹", "").replace("Rs.", "").replace("INR", "").strip()
            return Decimal(cleaned) if cleaned else None
        except Exception:
            return None

    @field_validator("currency", mode="before")
    @classmethod
    def default_currency(cls, v):
        if not v or not str(v).strip():
            return "INR"
        return str(v).strip().upper()[:10]

    @field_validator("attendees", "missing_fields", "warnings", mode="before")
    @classmethod
    def coerce_list(cls, v):
        if v is None:
            return []
        if isinstance(v, list):
            return [str(x) for x in v if x is not None]
        if isinstance(v, str) and v.strip():
            return [v.strip()]
        return []

    @field_validator("num_nights", mode="before")
    @classmethod
    def coerce_nights(cls, v):
        if v is None or v == "":
            return None
        try:
            n = int(float(str(v)))
            return n if n >= 0 else None
        except Exception:
            return None
