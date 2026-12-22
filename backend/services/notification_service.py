from typing import Optional
from sqlalchemy.orm import Session

from models import Notification, User
from services.auth_service import ROLE_FINANCE


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    notification_type: str = "info",
    related_claim_id: Optional[int] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title[:160],
        message=message,
        notification_type=notification_type,
        related_claim_id=related_claim_id,
        is_read=False,
    )
    db.add(notif)
    return notif


def notify_employee_by_emp_id(
    db: Session,
    employee_id: str,
    title: str,
    message: str,
    notification_type: str = "info",
    related_claim_id: Optional[int] = None,
) -> Optional[Notification]:
    user = db.query(User).filter(User.employee_id == employee_id, User.is_active.is_(True)).first()
    if not user:
        return None
    return create_notification(db, user.id, title, message, notification_type, related_claim_id)


def notify_finance_executives(
    db: Session,
    title: str,
    message: str,
    notification_type: str = "info",
    related_claim_id: Optional[int] = None,
) -> int:
    users = db.query(User).filter(User.role == ROLE_FINANCE, User.is_active.is_(True)).all()
    for u in users:
        create_notification(db, u.id, title, message, notification_type, related_claim_id)
    return len(users)


def serialize_notification(n: Notification) -> dict:
    return {
        "id": n.id,
        "user_id": n.user_id,
        "title": n.title,
        "message": n.message,
        "notification_type": n.notification_type,
        "related_claim_id": n.related_claim_id,
        "is_read": n.is_read,
        "created_at": n.created_at.isoformat() if n.created_at else None,
    }
