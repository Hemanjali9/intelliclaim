from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


ALLOWED_RULE_TYPES = {
    "date_window",
    "receipt_threshold",
    "amount_per_night",
    "amount_per_day",
    "amount_per_head",
    "travel_class_and_preapproval",
    "trip_duration_and_daily_cap",
    "prohibited_items",
    "duplicate_check",
    "missing_required_field",
    "monthly_approval_threshold",
    "amount_greater_than",
    "monthly_employee_total",
    "category_restriction",
    "approval_requirement",
}


class PolicyCreateSchema(BaseModel):
    policy_id: Optional[str] = None
    name: str = Field(..., min_length=2, max_length=150)
    description: str = Field(..., min_length=3)
    category: str = Field(default="General")
    rule_type: str
    conditions: Dict[str, Any] = Field(default_factory=dict)
    parameters: Dict[str, Any] = Field(default_factory=dict)
    effective_date: Optional[str] = None
    is_active: bool = True
    change_reason: Optional[str] = "Created via Policy Builder"


class PolicyUpdateSchema(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    rule_type: Optional[str] = None
    conditions: Optional[Dict[str, Any]] = None
    parameters: Optional[Dict[str, Any]] = None
    effective_date: Optional[str] = None
    is_active: Optional[bool] = None
    change_reason: Optional[str] = "Updated via Policy Editor"
    changed_by: Optional[str] = "Finance Executive"
