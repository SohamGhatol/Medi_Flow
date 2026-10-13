from flask import Flask, send_from_directory
from flask_cors import CORS
from flask_migrate import Migrate
from config import get_config
from models import db
from errors import register_error_handlers
from logging_config import configure_logging
import os

migrate = Migrate()


def create_app(config_object=None):
    app = Flask(__name__)
    app.config.from_object(config_object or get_config())

    # Configure logging
    configure_logging(app)

    # Disable strict slashes to prevent redirects
    app.url_map.strict_slashes = False

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Configure CORS from config (no more hardcoded origins)
    cors_origins = app.config.get("CORS_ORIGINS", ["http://localhost:3000"])
    CORS(app, resources={
        r"/*": {
            "origins": cors_origins,
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })

    _register_blueprints(app)
    _register_static_routes(app)
    register_error_handlers(app)

    return app


def _register_blueprints(app):
    # Staff Portal
    from routes.auth_routes import auth_bp
    from routes.medicine_routes import medicine_bp
    from routes.sales_routes import sales_bp
    from routes.purchase_routes import purchase_bp
    from routes.report_routes import report_bp
    from routes.demand_routes import demand_bp
    from routes.admin_routes import admin_bp
    from routes.chatbot_routes import chatbot_bp
    from routes.chatbot_routes_v2 import chatbot_v2_bp
    from routes.chatbot_training_routes import training_bp
    from routes.staff_order_routes import staff_order_bp
    from routes.replenishment_routes import replenishment_bp
    from routes.expiry_routes import expiry_bp
    from routes.dead_stock_routes import dead_stock_bp
    from routes.supplier_routes import supplier_bp

    # Customer Portal
    from routes.customer_auth_routes import customer_auth_bp
    from routes.customer_product_routes import customer_product_bp
    from routes.customer_cart_routes import customer_cart_bp
    from routes.customer_order_routes import customer_order_bp

    # Staff Portal Routes (keep existing url_prefix values unchanged)
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(medicine_bp, url_prefix="/api/medicines")
    app.register_blueprint(sales_bp, url_prefix="/api/sales")
    app.register_blueprint(purchase_bp, url_prefix="/api/purchase")
    app.register_blueprint(supplier_bp)  # /api/suppliers
    app.register_blueprint(report_bp, url_prefix="/api/reports")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(demand_bp, url_prefix="/api/demand")
    app.register_blueprint(chatbot_bp, url_prefix="/api/chat/old")   # legacy fallback
    app.register_blueprint(chatbot_v2_bp, url_prefix="/api/chat")    # primary chatbot
    app.register_blueprint(training_bp, url_prefix="/api/chat/training")
    app.register_blueprint(staff_order_bp, url_prefix="/api/staff")
    app.register_blueprint(replenishment_bp, url_prefix="/api/inventory/replenishment")
    app.register_blueprint(expiry_bp, url_prefix="/api/inventory/expiry")
    app.register_blueprint(dead_stock_bp, url_prefix="/api/inventory/dead-stock")

    # Customer Portal Routes
    app.register_blueprint(customer_auth_bp, url_prefix="/api/customer")
    app.register_blueprint(customer_product_bp, url_prefix="/api/shop")
    app.register_blueprint(customer_cart_bp, url_prefix="/api/customer")
    app.register_blueprint(customer_order_bp, url_prefix="/api/customer")


def _register_static_routes(app):
    @app.route("/")
    def index():
        return {"message": "Medi-Flow Systems API - Smart Management. Better Health."}

    @app.route("/uploads/prescriptions/<path:filename>")
    def serve_prescription(filename):
        uploads_dir = os.path.join(os.path.dirname(__file__), "uploads", "prescriptions")
        return send_from_directory(uploads_dir, filename)

    @app.route("/uploads/medicines/<path:filename>")
    def serve_medicine_image(filename):
        uploads_dir = os.path.join(os.path.dirname(__file__), "static", "uploads", "medicines")
        return send_from_directory(uploads_dir, filename)


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=True)
