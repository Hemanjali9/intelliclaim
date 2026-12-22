from models import AuditRun, Claim, Policy, Receipt, ReceiptExtraction


def serialize_extraction(ext: ReceiptExtraction | None, rec: Receipt | None = None):
    if not ext:
        return None
    raw = ext.raw_json if isinstance(ext.raw_json, dict) else {}
    line_items = raw.get("line_items") if isinstance(raw.get("line_items"), list) else []
    date_str = str(ext.receipt_date) if ext.receipt_date else None
    subtotal = float(ext.amount_before_gst) if ext.amount_before_gst is not None else None
    return {
        "id": ext.id,
        "receipt_id": ext.receipt_id,
        "extraction_type": ext.extraction_type,
        "vendor_name": ext.vendor_name,
        "bill_number": ext.bill_number,
        "receipt_date": date_str,
        "expense_date": date_str,
        "receipt_time": ext.receipt_time,
        "total_amount": float(ext.total_amount) if ext.total_amount is not None else None,
        "amount_before_gst": subtotal,
        "subtotal_before_gst": subtotal,
        "gst_amount": float(ext.gst_amount) if ext.gst_amount is not None else None,
        "currency": ext.currency,
        "expense_category": ext.expense_category,
        "payment_method": ext.payment_method,
        "employee_name": ext.employee_name,
        "company_gstin": ext.company_gstin,
        "vendor_gstin": ext.vendor_gstin,
        "city": ext.city,
        "hotel_name": ext.hotel_name,
        "num_nights": ext.num_nights,
        "breakfast_included": ext.breakfast_included,
        "attendees": ext.attendees or [],
        "flight_class": ext.flight_class,
        "train_class": ext.train_class,
        "prior_approval_ref": ext.prior_approval_ref,
        "amount_in_words": ext.amount_in_words,
        "business_purpose": ext.business_purpose,
        "line_items": line_items,
        "detected_language": rec.detected_language if rec else None,
        "extraction_confidence": ext.extraction_confidence,
        "original_ocr_text": rec.original_ocr_text if rec else None,
        "missing_fields": ext.missing_fields_json or [],
        "warnings": ext.warnings_json or [],
        "extraction_source": ext.extraction_source,
        "created_at": ext.created_at.isoformat() if ext.created_at else None,
    }


def serialize_receipt(rec: Receipt):
    orig_list = [e for e in rec.extractions if e.extraction_type == "original"]
    orig = sorted(orig_list, key=lambda x: x.id, reverse=True)[0] if orig_list else None
    corr_list = [e for e in rec.extractions if e.extraction_type == "corrected"]
    corr = sorted(corr_list, key=lambda x: x.id, reverse=True)[0] if corr_list else None
    return {
        "id": rec.id,
        "claim_id": rec.claim_id,
        "filename": rec.filename,
        "original_filename": rec.original_filename,
        "file_url": f"/api/receipts/{rec.id}/file",
        "file_type": rec.file_type,
        "file_size": rec.file_size,
        "sha256_hash": rec.sha256_hash,
        "phash": rec.phash,
        "ocr_status": rec.ocr_status,
        "detected_language": rec.detected_language,
        "language_confidence": rec.language_confidence,
        "original_ocr_text": rec.original_ocr_text,
        "normalized_ocr_text": rec.normalized_ocr_text,
        "translated_text": rec.translated_text,
        "processing_error": rec.processing_error,
        "original_extraction": serialize_extraction(orig, rec),
        "corrected_extraction": serialize_extraction(corr, rec),
        "effective_extraction": serialize_extraction(corr or orig, rec),
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
    }


def serialize_claim(claim: Claim, include_details: bool = False):
    data = {
        "id": claim.id,
        "claim_code": claim.claim_code,
        "employee_id": claim.employee_id,
        "employee_name": claim.employee.name if claim.employee else claim.employee_id,
        "employee_department": claim.employee.department if claim.employee else None,
        "submission_date": str(claim.submission_date) if claim.submission_date else None,
        "expense_date": str(claim.expense_date) if claim.expense_date else None,
        "city": claim.city,
        "city_tier": claim.city_tier,
        "category": claim.category,
        "trip_project_code": claim.trip_project_code,
        "business_purpose": claim.business_purpose,
        "employee_note": claim.employee_note,
        "trip_nights": claim.trip_nights,
        "claimed_amount": float(claim.claimed_amount or 0),
        "eligible_amount": float(claim.eligible_amount or 0),
        "excess_amount": float(claim.excess_amount or 0),
        "non_reimbursable_amount": float(claim.non_reimbursable_amount or 0),
        "audit_status": claim.audit_status,
        "status": getattr(claim, "status", None) or "SUBMITTED",
        "manager_approval_status": claim.manager_approval_status,
        "finance_head_approval_status": claim.finance_head_approval_status,
        "final_decision": claim.final_decision,
        "is_synthetic": claim.is_synthetic,
        "receipt_count": len(claim.receipts),
        "created_at": claim.created_at.isoformat() if claim.created_at else None,
        "updated_at": claim.updated_at.isoformat() if claim.updated_at else None,
    }

    if include_details:
        latest_run: AuditRun | None = next((r for r in claim.audit_runs if r.is_latest), None)
        data["receipts"] = [serialize_receipt(r) for r in claim.receipts]
        data["line_items"] = [
            {
                "id": li.id,
                "receipt_id": li.receipt_id,
                "description": li.description,
                "category": li.category,
                "quantity": li.quantity,
                "unit_price": float(li.unit_price or 0),
                "amount_before_gst": float(li.amount_before_gst or 0),
                "gst_amount": float(li.gst_amount or 0),
                "total_amount": float(li.total_amount or 0),
                "expense_date": str(li.expense_date) if li.expense_date else None,
                "city": li.city,
                "is_breakfast": li.is_breakfast,
                "is_prohibited": li.is_prohibited,
                "has_receipt": li.has_receipt,
                "primary_outcome": li.primary_outcome,
                "eligible_amount": float(li.eligible_amount or 0),
                "excess_amount": float(li.excess_amount or 0),
                "non_reimbursable_amount": float(li.non_reimbursable_amount or 0),
            }
            for li in claim.line_items
        ]
        data["latest_audit_run"] = (
            {
                "id": latest_run.id,
                "policy_version_summary": latest_run.policy_version_summary,
                "overall_outcome": latest_run.overall_outcome,
                "claimed_amount": float(latest_run.claimed_amount or 0),
                "eligible_amount": float(latest_run.eligible_amount or 0),
                "excess_amount": float(latest_run.excess_amount or 0),
                "non_reimbursable_amount": float(latest_run.non_reimbursable_amount or 0),
                "requires_manager_approval": latest_run.requires_manager_approval,
                "requires_finance_head_approval": latest_run.requires_finance_head_approval,
                "created_at": latest_run.created_at.isoformat() if latest_run.created_at else None,
                "results": [
                    {
                        "id": ar.id,
                        "line_item_id": ar.line_item_id,
                        "policy_id": ar.policy_id,
                        "outcome": ar.outcome,
                        "claimed_amount": float(ar.claimed_amount or 0),
                        "allowed_amount": float(ar.allowed_amount or 0),
                        "eligible_amount": float(ar.eligible_amount or 0),
                        "excess_amount": float(ar.excess_amount or 0),
                        "explanation": ar.explanation,
                        "required_action": ar.required_action,
                    }
                    for ar in latest_run.results
                ],
            }
            if latest_run
            else None
        )
        data["duplicate_matches"] = [
            {
                "id": dm.id,
                "receipt_id": dm.receipt_id,
                "matching_receipt_id": dm.matching_receipt_id,
                "matching_claim_id": dm.matching_claim_id,
                "vendor_name": dm.vendor_name,
                "bill_number": dm.bill_number,
                "receipt_date": str(dm.receipt_date) if dm.receipt_date else None,
                "amount": float(dm.amount) if dm.amount is not None else None,
                "match_reason": dm.match_reason,
                "similarity_score": dm.similarity_score,
                "resolved": dm.resolved,
            }
            for dm in claim.duplicate_matches
        ]
        data["approval_records"] = [
            {
                "id": ar.id,
                "approval_level": ar.approval_level,
                "approver_id": ar.approver_id,
                "approver_name": ar.approver_name,
                "status": ar.status,
                "reference_code": ar.reference_code,
                "notes": ar.notes,
                "updated_at": ar.updated_at.isoformat() if ar.updated_at else None,
            }
            for ar in claim.approval_records
        ]
        data["finance_decisions"] = [
            {
                "id": fd.id,
                "decision": fd.decision,
                "reviewer": fd.reviewer,
                "reason": fd.reason,
                "notes": fd.notes,
                "created_at": fd.created_at.isoformat() if fd.created_at else None,
            }
            for fd in sorted(claim.finance_decisions, key=lambda x: x.id, reverse=True)
        ]
        data["history"] = [
            {
                "id": h.id,
                "action": h.action,
                "actor": h.actor,
                "details": h.details,
                "created_at": h.created_at.isoformat() if h.created_at else None,
            }
            for h in sorted(claim.history, key=lambda x: x.id, reverse=True)
        ]
    return data


def serialize_policy(p: Policy):
    return {
        "id": p.id,
        "policy_id": p.policy_id,
        "name": p.name,
        "description": p.description,
        "category": p.category,
        "rule_type": p.rule_type,
        "conditions": p.conditions_json or {},
        "parameters": p.parameters_json or {},
        "effective_date": str(p.effective_date) if p.effective_date else None,
        "is_active": p.is_active,
        "version": p.version,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }
