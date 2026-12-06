"""Flask application factory and thin HTTP interface."""

from pathlib import Path
from datetime import date
import json, os, csv, io
from flask import Flask, request, jsonify, Response, g
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
from . import db, service, assistant, cloud
from .domain import DomainError, iso_date


def create_app(test_config=None):
    app = Flask(__name__, static_folder="static", static_url_path="/static")
    settings = {}
    config_path = os.environ.get("MAISON_CONFIG")
    if config_path:
        settings = json.loads(Path(config_path).read_text())
    if settings.get("currency", "AED") != "AED":
        raise ValueError("This edition supports AED only.")
    app.config.from_mapping(
        DATABASE=os.environ.get(
            "MAISON_DATABASE", settings.get("database", "instance/maison.sqlite3")
        ),
        AS_OF=os.environ.get(
            "MAISON_AS_OF", settings.get("as_of", date.today().isoformat())
        ),
        N8N_WEBHOOK=os.environ.get(
            "MAISON_N8N_WEBHOOK",
            settings.get(
                "n8n_webhook", "http://127.0.0.1:5678/webhook/maison-assistant"
            ),
        ),
        DATABASE_URL=os.environ.get(
            "DATABASE_URL_UNPOOLED", os.environ.get("DATABASE_URL", "")
        ),
        CLOUD_DEMO=os.environ.get("MAISON_CLOUD_DEMO") == "1",
        SECRET_KEY=os.environ.get("MAISON_SESSION_SECRET"),
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if os.environ.get("N8N_INTERNAL_URL"):
        app.config["N8N_WEBHOOK"] = (
            os.environ["N8N_INTERNAL_URL"].rstrip("/") + "/webhook/maison-assistant"
        )
    if test_config:
        app.config.update(test_config)
    iso_date(app.config["AS_OF"], "Reporting date")
    app.teardown_appcontext(db.close_db)
    if app.config["CLOUD_DEMO"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
        if not app.config["DATABASE_URL"] or not app.config["SECRET_KEY"]:
            raise ValueError("Cloud demo requires a database URL and session secret")
    else:
        with app.app_context():
            db.initialize()

    @app.before_request
    def protect_writes():
        if request.method in {"POST", "PATCH", "DELETE"}:
            if request.headers.get("X-Requested-With") != "Maison":
                raise DomainError("Missing application request header.", 403)
            origin = request.headers.get("Origin")
            if origin and origin != request.host_url.rstrip("/"):
                raise DomainError("Cross-origin writes are not allowed.", 403)
            if not request.is_json:
                raise DomainError("Use an application/json request body.", 415)
            if not isinstance(request.get_json(silent=True), dict):
                raise DomainError("Request body must be a JSON object.")

    app.before_request(cloud.prepare_workspace)

    @app.after_request
    def headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return cloud.set_cookie(response)

    @app.errorhandler(DomainError)
    def domain_error(error):
        return jsonify(error=str(error)), error.status

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    def database_error(error):
        app.logger.error("Database operation failed: %s", type(error).__name__)
        return jsonify(error="Database unavailable. Please retry."), 503

    for error_type in db.OperationalError:
        app.register_error_handler(error_type, database_error)

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/health")
    def health():
        db.get_db().execute("SELECT 1")
        return jsonify(status="ok", version="1.0.0")

    @app.get("/api/snapshot")
    def snapshot():
        result = service.snapshot(app.config["AS_OF"])
        result["mode"] = "cloud_demo" if app.config["CLOUD_DEMO"] else "local"
        result["workspace_expires"] = getattr(g, "demo_expires", None)
        return jsonify(result)

    for path, handler in [
        ("tenants", service.create_tenant),
        ("properties", service.create_property),
        ("units", service.create_unit),
        ("leases", service.create_lease),
        ("invoices", service.create_invoice),
    ]:

        def create(handler=handler):
            return jsonify(id=handler(request.get_json())), 201

        app.add_url_rule(
            "/api/" + path,
            endpoint="create_" + path,
            view_func=create,
            methods=["POST"],
        )

    @app.post("/api/assistant")
    def ai_assistant():
        return jsonify(assistant.respond(request.get_json(), app.config["AS_OF"]))

    @app.post("/api/payments")
    def pay():
        key, created = service.record_payment(request.get_json(), app.config["AS_OF"])
        return jsonify(id=key, created=created), 201 if created else 200

    @app.post("/api/tickets")
    def ticket():
        return jsonify(
            id=service.create_ticket(request.get_json(), app.config["AS_OF"])
        ), 201

    @app.patch("/api/tickets/<int:key>")
    def status(key):
        return jsonify(
            id=service.update_ticket(key, request.get_json(), app.config["AS_OF"])
        )

    @app.patch("/api/leases/<int:key>/end")
    def end(key):
        return jsonify(
            id=service.end_lease(key, request.get_json(), app.config["AS_OF"])
        )

    @app.get("/api/ledger.csv")
    def ledger():
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "Invoice",
                "Tenant",
                "Property",
                "Unit",
                "Period",
                "Due date",
                "Amount AED",
                "Paid AED",
                "Balance AED",
                "Status",
            ]
        )
        for i in service.snapshot(app.config["AS_OF"])["invoices"]:

            def safe(value):
                value = str(value)
                return (
                    "'" + value
                    if value.lstrip().startswith(("=", "+", "-", "@"))
                    else value
                )

            writer.writerow(
                [
                    i["id"],
                    safe(i["tenant_name"]),
                    safe(i["property_name"]),
                    safe(i["unit_label"]),
                    i["period"],
                    i["due_date"],
                    f"{i['amount_minor'] / 100:.2f}",
                    f"{i['paid_minor'] / 100:.2f}",
                    f"{i['balance_minor'] / 100:.2f}",
                    i["state"],
                ]
            )
        return Response(
            out.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=maison-rent-ledger.csv"
            },
        )

    return app
