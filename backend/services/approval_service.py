from sqlalchemy.orm import Session

from models import ApprovalRecord, AuditHistory, Claim, FinanceDecision
from services.notification_service import notify_employee_by_emp_id


def process_approval(
    db: Session,
    claim: Claim,
    reviewer: str,
    approval_level: str = "final",
    approver_name: str | None = None,
    reference_code: str | None = None,
    notes: str | None = None,
) -> Claim:
    """
    Process Manager, Finance Head, or Final Finance approval.
    Prevents final approval if mandatory Manager or Finance Head approval is incomplete.
    """
    prev_status = claim.status
    if approval_level == "manager":
        rec = db.query(ApprovalRecord).filter(
            ApprovalRecord.claim_id == claim.id, ApprovalRecord.approval_level == "manager"
        ).first()
        if rec:
            rec.status = "Approved"
            if approver_name:
                rec.approver_name = approver_name
            rec.reference_code = reference_code
            rec.notes = notes
        claim.manager_approval_status = "Approved"
        claim.status = "UNDER_REVIEW"
        db.add(AuditHistory(
            claim_id=claim.id,
            action="Manager Approved",
            actor=approver_name or reviewer,
            previous_status=prev_status,
            new_status=claim.status,
            details=notes,
        ))

    elif approval_level == "finance_head":
        rec = db.query(ApprovalRecord).filter(
            ApprovalRecord.claim_id == claim.id, ApprovalRecord.approval_level == "finance_head"
        ).first()
        if rec:
            rec.status = "Approved"
            if approver_name:
                rec.approver_name = approver_name
            rec.reference_code = reference_code
            rec.notes = notes
        claim.finance_head_approval_status = "Approved"
        db.add(AuditHistory(
            claim_id=claim.id,
            action="Finance Head Approved",
            actor=approver_name or reviewer,
            previous_status=prev_status,
            new_status=claim.status,
            details=notes,
        ))

    elif approval_level == "final":
        if claim.manager_approval_status != "Approved":
            raise ValueError("Cannot grant final approval: Manager approval is still pending.")
        if claim.finance_head_approval_status == "Pending":
            raise ValueError("Cannot grant final approval: Finance Head approval is required (> ₹25,000/month) and still pending.")

        claim.final_decision = "Approved"
        claim.status = "APPROVED"
        db.add(FinanceDecision(claim_id=claim.id, decision="Approved", reviewer=reviewer, notes=notes))
        db.add(AuditHistory(
            claim_id=claim.id,
            action="Final Approved",
            actor=reviewer,
            previous_status=prev_status,
            new_status="APPROVED",
            details=notes,
        ))
        notify_employee_by_emp_id(
            db,
            claim.employee_id,
            f"Claim {claim.claim_code} Approved",
            f"Your expense claim {claim.claim_code} has been approved by {reviewer}.",
            notification_type="success",
            related_claim_id=claim.id,
        )

    else:
        raise ValueError(f"Invalid approval_level: {approval_level}")

    db.commit()
    db.refresh(claim)
    return claim


def process_rejection(db: Session, claim: Claim, reviewer: str, reason: str, notes: str | None = None) -> Claim:
    prev_status = claim.status
    claim.final_decision = "Rejected"
    claim.status = "REJECTED"
    db.add(FinanceDecision(claim_id=claim.id, decision="Rejected", reviewer=reviewer, reason=reason, notes=notes))
    db.add(AuditHistory(
        claim_id=claim.id,
        action="Claim Rejected",
        actor=reviewer,
        previous_status=prev_status,
        new_status="REJECTED",
        details=f"Reason: {reason}",
    ))
    notify_employee_by_emp_id(
        db,
        claim.employee_id,
        f"Claim {claim.claim_code} Rejected",
        f"Your expense claim {claim.claim_code} was rejected. Reason: {reason}",
        notification_type="error",
        related_claim_id=claim.id,
    )
    db.commit()
    db.refresh(claim)
    return claim


def process_request_info(db: Session, claim: Claim, reviewer: str, message: str) -> Claim:
    prev_status = claim.status
    claim.final_decision = "Info Requested"
    claim.audit_status = "Needs Info"
    claim.status = "NEEDS_INFORMATION"
    db.add(FinanceDecision(claim_id=claim.id, decision="Info Requested", reviewer=reviewer, reason=message))
    db.add(AuditHistory(
        claim_id=claim.id,
        action="Information Requested",
        actor=reviewer,
        previous_status=prev_status,
        new_status="NEEDS_INFORMATION",
        details=message,
    ))
    notify_employee_by_emp_id(
        db,
        claim.employee_id,
        f"More Information Needed — {claim.claim_code}",
        f"Finance requested additional info on {claim.claim_code}: {message}",
        notification_type="action_required",
        related_claim_id=claim.id,
    )
    db.commit()
    db.refresh(claim)
    return claim


def add_internal_note(db: Session, claim: Claim, reviewer: str, note: str) -> Claim:
    db.add(FinanceDecision(claim_id=claim.id, decision="Note", reviewer=reviewer, notes=note))
    db.add(AuditHistory(claim_id=claim.id, action="Internal Note Added", actor=reviewer, details=note))
    db.commit()
    db.refresh(claim)
    return claim
