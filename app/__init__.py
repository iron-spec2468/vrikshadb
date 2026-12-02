"""VrikshaDB portal: Flask + PostgreSQL (role-switched per request) + MongoDB."""
import hmac
import os
import secrets
from datetime import timedelta
from pathlib import Path

from flask import Flask, abort, render_template, request, session

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def create_app(test_config=None):
    load_env()
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        PG_DSN=os.environ.get("PG_DSN", "postgresql://vk_web:vk-web-local-password@127.0.0.1:5432/vrikshadb"),
        MONGO_URI=os.environ.get("MONGO_URI", "mongodb://127.0.0.1:27017"),
        MONGO_DB=os.environ.get("MONGO_DB", "vrikshadb"),
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,                      # requests over 8 MB are refused (413)
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        UPLOAD_DIR=str(Path(__file__).resolve().parent / "static" / "uploads"),
        LOGIN_MAX_FAILS=5,
        LOGIN_WINDOW_SEC=15 * 60,
    )
    if test_config:
        app.config.update(test_config)
    Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)

    # ---- CSRF: every POST must carry the per-session token (constant-time comparison)
    def csrf_token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        return session["csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def csrf_protect():
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            if not session.get("csrf") or not hmac.compare_digest(session["csrf"], sent):
                abort(400)

    # ---- security headers
    @app.after_request
    def headers(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' https://unpkg.com; style-src 'self' https://unpkg.com; "
            "img-src 'self' data: https://upload.wikimedia.org https://thumb.wikimedia.org https://tile.openstreetmap.org https://*.tile.openstreetmap.org https://server.arcgisonline.com https://unpkg.com; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if session.get("admin_id"):
            resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.context_processor
    def inject():
        return {"admin_name": session.get("admin_name"), "is_admin": bool(session.get("admin_id"))}

    for code, msg in ((400, "The request could not be verified (missing or wrong form token)."),
                      (403, "You are not allowed to open this page."), (404, "Page not found."),
                      (413, "The upload is too large (limit 8 MB)."),
                      (429, "Too many sign-in attempts. Please wait 15 minutes and try again.")):
        app.register_error_handler(code, lambda e, code=code, msg=msg: (
            render_template("error.html", code=code, message=msg), code))

    from . import admin, plan, public, quality
    app.register_blueprint(public.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(plan.bp)
    app.register_blueprint(quality.bp)
    return app
