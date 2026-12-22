import logging
import os
from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import text

from config import Config
from database import SessionLocal, init_db
from routes.audit_routes import audit_bp
from routes.auth_routes import auth_bp
from routes.claim_routes import claim_bp
from routes.dashboard_routes import dashboard_bp
from routes.employee_routes import employee_bp
from routes.finance_routes import finance_bp
from routes.notification_routes import notification_bp
from routes.policy_routes import policy_bp
from routes.receipt_routes import receipt_bp
from routes.report_routes import report_bp
from routes.settings_routes import settings_bp

logging.basicConfig(level=logging.INFO)


def create_app() -> Flask:
    app = Flask(__name__)
    app.url_map.strict_slashes = False
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH
    Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

    CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGINS}}, supports_credentials=True)

    init_db()

    app.register_blueprint(auth_bp)
    app.register_blueprint(employee_bp)
    app.register_blueprint(notification_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(claim_bp)
    app.register_blueprint(receipt_bp)
    app.register_blueprint(audit_bp)
    app.register_blueprint(policy_bp)
    app.register_blueprint(finance_bp)
    app.register_blueprint(report_bp)
    app.register_blueprint(settings_bp)

    @app.route("/api/health", methods=["GET"])
    def health():
        db = SessionLocal()
        try:
            db.execute(text("SELECT 1"))
            db_status = "connected"
        except Exception as exc:
            return jsonify({
                "status": "unhealthy",
                "service": "Expense Claim Auditor API",
                "database": f"error: {exc}",
            }), 503
        finally:
            db.close()

        groq_ok, groq_code, groq_msg = Config.get_groq_key_status()
        return jsonify({
            "status": "ok",
            "service": "Expense Claim Auditor API",
            "database": db_status,
            "environment": os.environ.get("FLASK_ENV", "development"),
            "reference_date": Config.REFERENCE_DATE,
            "groq_configured": groq_ok,
            "groq_status": groq_code,
            "groq_message": groq_msg,
            "groq_model": Config.GROQ_MODEL,
        })

    @app.errorhandler(404)
    def not_found(_e):
        logging.warning("HTTP 404 | method=%s path=%s", request.method, request.path)
        return jsonify({
            "error": f"Requested API endpoint or resource was not found: {request.method} {request.path}",
            "method": request.method,
            "path": request.path,
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(_e):
        logging.warning("HTTP 405 | method=%s path=%s", request.method, request.path)
        return jsonify({
            "error": f"HTTP method {request.method} not allowed for {request.path}.",
            "method": request.method,
            "path": request.path,
        }), 405

    @app.errorhandler(413)
    def too_large(_e):
        return jsonify({"error": "Uploaded file exceeds maximum allowed size (16 MB)."}), 413

    @app.errorhandler(500)
    def internal_error(_e):
        return jsonify({"error": "An unexpected internal error occurred."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
