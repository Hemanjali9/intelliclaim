from flask import Blueprint, g, jsonify, request

from database import SessionLocal
from middleware.auth import require_auth
from models import Notification
from services.notification_service import serialize_notification

notification_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notification_bp.route("", methods=["GET"])
@require_auth
def list_notifications():
    db = SessionLocal()
    try:
        unread_only = request.args.get("unread_only", "false").lower() in ("1", "true", "yes")
        q = db.query(Notification).filter(Notification.user_id == g.current_user_id)
        if unread_only:
            q = q.filter(Notification.is_read.is_(False))
        items = q.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(100).all()
        unread_count = (
            db.query(Notification)
            .filter(Notification.user_id == g.current_user_id, Notification.is_read.is_(False))
            .count()
        )
        return jsonify({
            "notifications": [serialize_notification(n) for n in items],
            "unread_count": unread_count,
        })
    finally:
        db.close()


@notification_bp.route("/unread-count", methods=["GET"])
@require_auth
def unread_count():
    db = SessionLocal()
    try:
        cnt = (
            db.query(Notification)
            .filter(Notification.user_id == g.current_user_id, Notification.is_read.is_(False))
            .count()
        )
        return jsonify({"unread_count": cnt})
    finally:
        db.close()


@notification_bp.route("/<int:notif_id>/read", methods=["PUT", "POST"])
@require_auth
def mark_read(notif_id: int):
    db = SessionLocal()
    try:
        notif = (
            db.query(Notification)
            .filter(Notification.id == notif_id, Notification.user_id == g.current_user_id)
            .first()
        )
        if not notif:
            return jsonify({"error": "Notification not found."}), 404
        notif.is_read = True
        db.commit()
        return jsonify({"notification": serialize_notification(notif)})
    finally:
        db.close()


@notification_bp.route("/read-all", methods=["PUT", "POST"])
@require_auth
def mark_all_read():
    db = SessionLocal()
    try:
        updated = (
            db.query(Notification)
            .filter(Notification.user_id == g.current_user_id, Notification.is_read.is_(False))
            .update({"is_read": True}, synchronize_session=False)
        )
        db.commit()
        return jsonify({"marked_read": updated})
    finally:
        db.close()
