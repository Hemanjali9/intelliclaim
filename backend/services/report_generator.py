import csv
import io
from typing import List
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from models import Claim


def generate_claims_csv(db: Session) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Claim Code",
        "Employee ID",
        "Employee Name",
        "Department",
        "Submission Date",
        "Expense Date",
        "City",
        "City Tier",
        "Category",
        "Trip/Project",
        "Claimed Amount (INR)",
        "Eligible Amount (INR)",
        "Excess Amount (INR)",
        "Non-Reimbursable (INR)",
        "Audit Status",
        "Manager Approval",
        "Finance Head Approval",
        "Final Decision",
    ])

    claims: List[Claim] = db.query(Claim).order_by(Claim.created_at.desc()).all()
    for c in claims:
        writer.writerow([
            c.claim_code,
            c.employee_id,
            c.employee.name if c.employee else "",
            c.employee.department if c.employee else "",
            str(c.submission_date or ""),
            str(c.expense_date or ""),
            c.city or "",
            c.city_tier or "",
            c.category or "",
            c.trip_project_code or "",
            f"{float(c.claimed_amount or 0):.2f}",
            f"{float(c.eligible_amount or 0):.2f}",
            f"{float(c.excess_amount or 0):.2f}",
            f"{float(c.non_reimbursable_amount or 0):.2f}",
            c.audit_status,
            c.manager_approval_status,
            c.finance_head_approval_status,
            c.final_decision,
        ])
    return output.getvalue()


def generate_claims_pdf(db: Session) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Meridian Services Pvt Ltd — Expense Claim Audit Report", styles["Title"]))
    elements.append(Spacer(1, 10))

    claims: List[Claim] = db.query(Claim).order_by(Claim.created_at.desc()).all()
    table_data = [[
        "Claim ID", "Employee", "Date", "City", "Category",
        "Claimed", "Eligible", "Excess", "Non-Reimb", "Audit Status", "Decision"
    ]]

    for c in claims:
        table_data.append([
            c.claim_code,
            f"{c.employee.name if c.employee else c.employee_id}",
            str(c.expense_date or "-"),
            c.city or "-",
            c.category or "-",
            f"INR {float(c.claimed_amount or 0):.2f}",
            f"INR {float(c.eligible_amount or 0):.2f}",
            f"INR {float(c.excess_amount or 0):.2f}",
            f"INR {float(c.non_reimbursable_amount or 0):.2f}",
            c.audit_status,
            c.final_decision,
        ])

    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#7776C7")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E9EAF1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(table)
    doc.build(elements)
    buffer.seek(0)
    return buffer.read()
