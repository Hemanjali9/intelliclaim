from decimal import Decimal
from typing import Any, Dict, List

from models import Claim, ExpenseLineItem, Policy


def evaluate_custom_policy(
    policy: Policy,
    claim: Claim,
    item: ExpenseLineItem,
    monthly_employee_total: Decimal,
) -> Dict[str, Any] | None:
    """
    Safely evaluate user-created dynamic policies without executing arbitrary code.
    Supported rule_types:
      - amount_greater_than
      - category_restriction
      - monthly_employee_total
      - approval_requirement
      - missing_required_field
    """
    conditions = policy.conditions_json or {}
    params = policy.parameters_json or {}
    target_cat = conditions.get("category") or policy.category

    # Category filter (if not General/All)
    if target_cat and target_cat not in ("General", "All", "*"):
        if (item.category or "").lower() != target_cat.lower():
            return None

    rule_type = policy.rule_type
    item_total = Decimal(str(item.total_amount or 0))
    outcome_action = params.get("outcome", "Over Limit")

    if rule_type == "amount_greater_than":
        threshold = Decimal(str(params.get("threshold", 0)))
        if item_total > threshold:
            if outcome_action == "Not Reimbursable":
                return {
                    "policy_id": policy.policy_id,
                    "outcome": "Not Reimbursable",
                    "claimed_amount": item_total,
                    "allowed_amount": Decimal("0.00"),
                    "eligible_amount": Decimal("0.00"),
                    "excess_amount": Decimal("0.00"),
                    "non_reimbursable_amount": item_total,
                    "explanation": f"{policy.name}: ₹{item_total} in {item.category} exceeds threshold ₹{threshold}.",
                    "required_action": "Remove non-reimbursable expense",
                }
            return {
                "policy_id": policy.policy_id,
                "outcome": "Over Limit",
                "claimed_amount": item_total,
                "allowed_amount": threshold,
                "eligible_amount": threshold,
                "excess_amount": (item_total - threshold).quantize(Decimal("0.01")),
                "non_reimbursable_amount": Decimal("0.00"),
                "explanation": f"{policy.name}: ₹{item_total} exceeds limit of ₹{threshold}.",
                "required_action": "Finance review for excess amount",
            }

    elif rule_type == "category_restriction":
        return {
            "policy_id": policy.policy_id,
            "outcome": "Not Reimbursable",
            "claimed_amount": item_total,
            "allowed_amount": Decimal("0.00"),
            "eligible_amount": Decimal("0.00"),
            "excess_amount": Decimal("0.00"),
            "non_reimbursable_amount": item_total,
            "explanation": f"{policy.name}: Category '{item.category}' is restricted/not reimbursable.",
            "required_action": "Reject or exclude restricted category",
        }

    elif rule_type == "monthly_employee_total":
        threshold = Decimal(str(params.get("threshold", 25000)))
        if monthly_employee_total > threshold:
            return {
                "policy_id": policy.policy_id,
                "outcome": "Needs Info",
                "claimed_amount": item_total,
                "allowed_amount": item_total,
                "eligible_amount": item_total,
                "excess_amount": Decimal("0.00"),
                "non_reimbursable_amount": Decimal("0.00"),
                "explanation": f"{policy.name}: Monthly employee total ₹{monthly_employee_total} exceeds ₹{threshold}.",
                "required_action": "Additional approval required",
            }

    elif rule_type == "approval_requirement":
        threshold = Decimal(str(params.get("threshold", 0)))
        if item_total >= threshold:
            return {
                "policy_id": policy.policy_id,
                "outcome": "Needs Info",
                "claimed_amount": item_total,
                "allowed_amount": item_total,
                "eligible_amount": item_total,
                "excess_amount": Decimal("0.00"),
                "non_reimbursable_amount": Decimal("0.00"),
                "explanation": f"{policy.name}: Requires explicit approval for amounts >= ₹{threshold}.",
                "required_action": "Obtain required approval",
            }

    elif rule_type == "missing_required_field":
        req_fields: List[str] = conditions.get("required_fields", [])
        missing = [f for f in req_fields if not getattr(claim, f, None)]
        if missing:
            return {
                "policy_id": policy.policy_id,
                "outcome": "Needs Info",
                "claimed_amount": item_total,
                "allowed_amount": item_total,
                "eligible_amount": item_total,
                "excess_amount": Decimal("0.00"),
                "non_reimbursable_amount": Decimal("0.00"),
                "explanation": f"{policy.name}: Missing required field(s): {', '.join(missing)}.",
                "required_action": f"Provide {', '.join(missing)}",
            }

    return None
