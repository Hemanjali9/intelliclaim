from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    JSON,
)
from sqlalchemy.orm import relationship
from database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(String(20), ForeignKey("employees.employee_id"), unique=True, nullable=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="EMPLOYEE", index=True)  # EMPLOYEE | FINANCE_EXECUTIVE
    department = Column(String(80), nullable=True)
    designation = Column(String(80), nullable=True)
    registration_status = Column(String(20), nullable=False, default="APPROVED")  # PENDING | APPROVED | REJECTED
    is_active = Column(Boolean, default=True, nullable=False)
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    employee = relationship("Employee", foreign_keys=[employee_id])
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(120), nullable=False)
    department = Column(String(80), nullable=False)
    designation = Column(String(80), nullable=False)
    base_city = Column(String(80), nullable=False)
    manager_id = Column(String(20), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    claims = relationship("Claim", back_populates="employee", cascade="all, delete-orphan")


class TripProject(Base):
    __tablename__ = "trips_projects"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(30), unique=True, nullable=False, index=True)
    type = Column(String(30), nullable=False)
    name = Column(String(150), nullable=False)
    city = Column(String(80), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    employee_id = Column(String(20), ForeignKey("employees.employee_id"), nullable=True)


class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, index=True)
    claim_code = Column(String(30), unique=True, nullable=False, index=True)
    employee_id = Column(String(20), ForeignKey("employees.employee_id"), nullable=False, index=True)
    submission_date = Column(Date, nullable=False)
    expense_date = Column(Date, nullable=True, index=True)
    city = Column(String(80), nullable=True)
    city_tier = Column(Integer, nullable=True)
    category = Column(String(60), nullable=True, index=True)
    trip_project_code = Column(String(60), nullable=True)
    business_purpose = Column(Text, nullable=True)
    employee_note = Column(Text, nullable=True)
    trip_nights = Column(Integer, nullable=True)

    claimed_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    eligible_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    excess_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    non_reimbursable_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)

    audit_status = Column(String(40), default="Pending", nullable=False, index=True)
    status = Column(String(40), default="SUBMITTED", nullable=False, index=True)
    manager_approval_status = Column(String(30), default="Pending", nullable=False)
    finance_head_approval_status = Column(String(30), default="Not Required", nullable=False)
    final_decision = Column(String(40), default="Pending", nullable=False, index=True)
    is_synthetic = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    employee = relationship("Employee", back_populates="claims")
    receipts = relationship("Receipt", back_populates="claim", cascade="all, delete-orphan")
    line_items = relationship("ExpenseLineItem", back_populates="claim", cascade="all, delete-orphan")
    audit_runs = relationship("AuditRun", back_populates="claim", cascade="all, delete-orphan")
    audit_results = relationship("AuditResult", back_populates="claim", cascade="all, delete-orphan")
    duplicate_matches = relationship(
        "DuplicateMatch",
        foreign_keys="DuplicateMatch.claim_id",
        back_populates="claim",
        cascade="all, delete-orphan",
    )
    finance_decisions = relationship("FinanceDecision", back_populates="claim", cascade="all, delete-orphan")
    approval_records = relationship("ApprovalRecord", back_populates="claim", cascade="all, delete-orphan")
    history = relationship("AuditHistory", back_populates="claim", cascade="all, delete-orphan")


class Receipt(Base):
    __tablename__ = "receipts"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=True, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=False)
    file_size = Column(Integer, nullable=False)
    sha256_hash = Column(String(64), nullable=False, index=True)
    phash = Column(String(64), nullable=True, index=True)

    ocr_status = Column(String(30), default="Pending", nullable=False)
    detected_language = Column(String(40), nullable=True)
    language_confidence = Column(Float, nullable=True)
    original_ocr_text = Column(Text, nullable=True)
    normalized_ocr_text = Column(Text, nullable=True)
    translated_text = Column(Text, nullable=True)
    processing_error = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow)

    claim = relationship("Claim", back_populates="receipts")
    extractions = relationship("ReceiptExtraction", back_populates="receipt", cascade="all, delete-orphan")
    line_items = relationship("ExpenseLineItem", back_populates="receipt")


class ReceiptExtraction(Base):
    __tablename__ = "receipt_extractions"

    id = Column(Integer, primary_key=True, index=True)
    receipt_id = Column(Integer, ForeignKey("receipts.id"), nullable=False, index=True)
    extraction_type = Column(String(20), default="original", nullable=False)  # original | corrected

    vendor_name = Column(String(200), nullable=True)
    bill_number = Column(String(100), nullable=True, index=True)
    receipt_date = Column(Date, nullable=True)
    receipt_time = Column(String(30), nullable=True)
    total_amount = Column(Numeric(12, 2), nullable=True)
    amount_before_gst = Column(Numeric(12, 2), nullable=True)
    gst_amount = Column(Numeric(12, 2), nullable=True)
    currency = Column(String(10), default="INR", nullable=False)
    expense_category = Column(String(60), nullable=True)
    payment_method = Column(String(60), nullable=True)
    employee_name = Column(String(120), nullable=True)
    company_gstin = Column(String(30), nullable=True)
    vendor_gstin = Column(String(30), nullable=True)
    city = Column(String(80), nullable=True)
    hotel_name = Column(String(200), nullable=True)
    num_nights = Column(Integer, nullable=True)
    breakfast_included = Column(Boolean, default=False)
    attendees = Column(JSON, nullable=True)
    flight_class = Column(String(40), nullable=True)
    train_class = Column(String(40), nullable=True)
    prior_approval_ref = Column(String(80), nullable=True)
    amount_in_words = Column(String(255), nullable=True)
    business_purpose = Column(Text, nullable=True)

    raw_json = Column(JSON, nullable=True)
    missing_fields_json = Column(JSON, nullable=True)
    warnings_json = Column(JSON, nullable=True)
    extraction_confidence = Column(Float, nullable=True)
    extraction_source = Column(String(30), default="groq", nullable=False)  # groq | fallback | manual
    created_at = Column(DateTime(timezone=True), default=utcnow)

    receipt = relationship("Receipt", back_populates="extractions")


class ExpenseLineItem(Base):
    __tablename__ = "expense_line_items"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False, index=True)
    receipt_id = Column(Integer, ForeignKey("receipts.id"), nullable=True, index=True)

    description = Column(String(255), nullable=False)
    category = Column(String(60), nullable=False, index=True)
    quantity = Column(Integer, default=1, nullable=False)
    unit_price = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    amount_before_gst = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    gst_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)

    expense_date = Column(Date, nullable=True, index=True)
    city = Column(String(80), nullable=True)
    is_breakfast = Column(Boolean, default=False)
    is_prohibited = Column(Boolean, default=False)
    has_receipt = Column(Boolean, default=True)

    primary_outcome = Column(String(40), default="Pending", nullable=False)
    eligible_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    excess_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    non_reimbursable_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    claim = relationship("Claim", back_populates="line_items")
    receipt = relationship("Receipt", back_populates="line_items")


class Policy(Base):
    __tablename__ = "policies"

    id = Column(Integer, primary_key=True, index=True)
    policy_id = Column(String(30), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(60), nullable=False)
    rule_type = Column(String(60), nullable=False)
    conditions_json = Column(JSON, nullable=False, default=dict)
    parameters_json = Column(JSON, nullable=False, default=dict)
    effective_date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    versions = relationship("PolicyVersion", back_populates="policy", cascade="all, delete-orphan")


class PolicyVersion(Base):
    __tablename__ = "policy_versions"

    id = Column(Integer, primary_key=True, index=True)
    policy_db_id = Column(Integer, ForeignKey("policies.id"), nullable=False, index=True)
    policy_id = Column(String(30), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    snapshot_json = Column(JSON, nullable=False)
    changed_by = Column(String(80), default="Finance Admin", nullable=False)
    change_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    policy = relationship("Policy", back_populates="versions")


class AuditRun(Base):
    __tablename__ = "audit_runs"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False, index=True)
    policy_version_summary = Column(JSON, nullable=False, default=dict)
    overall_outcome = Column(String(40), nullable=False)
    claimed_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    eligible_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    excess_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    non_reimbursable_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    requires_manager_approval = Column(Boolean, default=True, nullable=False)
    requires_finance_head_approval = Column(Boolean, default=False, nullable=False)
    is_latest = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    claim = relationship("Claim", back_populates="audit_runs")
    results = relationship("AuditResult", back_populates="audit_run", cascade="all, delete-orphan")


class AuditResult(Base):
    __tablename__ = "audit_results"

    id = Column(Integer, primary_key=True, index=True)
    audit_run_id = Column(Integer, ForeignKey("audit_runs.id"), nullable=False, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False, index=True)
    line_item_id = Column(Integer, ForeignKey("expense_line_items.id"), nullable=True)
    policy_id = Column(String(30), nullable=False, index=True)
    outcome = Column(String(40), nullable=False)
    claimed_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    allowed_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    eligible_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    excess_amount = Column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    explanation = Column(Text, nullable=False)
    required_action = Column(String(200), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    audit_run = relationship("AuditRun", back_populates="results")
    claim = relationship("Claim", back_populates="audit_results")


class DuplicateMatch(Base):
    __tablename__ = "duplicate_matches"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False, index=True)
    receipt_id = Column(Integer, ForeignKey("receipts.id"), nullable=True)
    matching_receipt_id = Column(Integer, ForeignKey("receipts.id"), nullable=True)
    matching_claim_id = Column(Integer, ForeignKey("claims.id"), nullable=True)
    vendor_name = Column(String(200), nullable=True)
    bill_number = Column(String(100), nullable=True)
    receipt_date = Column(Date, nullable=True)
    amount = Column(Numeric(12, 2), nullable=True)
    match_reason = Column(String(200), nullable=False)
    similarity_score = Column(Float, nullable=True)
    resolved = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    claim = relationship("Claim", foreign_keys=[claim_id], back_populates="duplicate_matches")


class FinanceDecision(Base):
    __tablename__ = "finance_decisions"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False, index=True)
    decision = Column(String(40), nullable=False)  # Approved | Rejected | Info Requested | Note
    reviewer = Column(String(120), default="Anita (Finance Executive)", nullable=False)
    reason = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    claim = relationship("Claim", back_populates="finance_decisions")


class ApprovalRecord(Base):
    __tablename__ = "approval_records"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False, index=True)
    approval_level = Column(String(30), nullable=False)  # manager | finance_head
    approver_id = Column(String(20), nullable=True)
    approver_name = Column(String(120), nullable=True)
    status = Column(String(30), default="Pending", nullable=False)  # Pending | Approved | Rejected | Not Required
    reference_code = Column(String(80), nullable=True)
    notes = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    claim = relationship("Claim", back_populates="approval_records")


class AuditHistory(Base):
    __tablename__ = "audit_history"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False, index=True)
    action = Column(String(80), nullable=False)
    actor = Column(String(120), default="System", nullable=False)
    actor_id = Column(Integer, nullable=True)
    actor_role = Column(String(30), nullable=True)
    previous_status = Column(String(40), nullable=True)
    new_status = Column(String(40), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    claim = relationship("Claim", back_populates="history")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(40), default="info", nullable=False)  # info | success | warning | error | action_required
    related_claim_id = Column(Integer, ForeignKey("claims.id"), nullable=True, index=True)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="notifications")


class ReceiptCorrection(Base):
    __tablename__ = "receipt_corrections"

    id = Column(Integer, primary_key=True, index=True)
    receipt_id = Column(Integer, ForeignKey("receipts.id"), nullable=False, index=True)
    field_name = Column(String(80), nullable=False)
    previous_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    changed_by = Column(String(120), nullable=False)
    changed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ClaimComment(Base):
    __tablename__ = "claim_comments"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    author_name = Column(String(120), nullable=False)
    author_role = Column(String(30), nullable=False)
    comment = Column(Text, nullable=False)
    is_internal = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ApplicationSetting(Base):
    __tablename__ = "application_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(80), unique=True, nullable=False, index=True)
    value_json = Column(JSON, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


Index("ix_claims_emp_date", Claim.employee_id, Claim.expense_date)
Index("ix_line_items_claim_cat", ExpenseLineItem.claim_id, ExpenseLineItem.category)
