# Medi-Flow Systems — Implementation Plan

Scope: fix the known gaps and apply these quality goals across backend and frontend:
1. Separate business logic from UI components
2. Remove duplicate and dead code
3. Consistent naming conventions
4. Proper error handling everywhere
5. Separate environment config from code
6. Modularize reusable components
7. Proper state management

> **How to use with Antigravity:** Execute the phases in order. One phase = one branch/commit = one agent session. Paste the "Agent prompt" at the end of each phase. Code blocks are **templates written against the schema in CLAUDE.md**. I have not seen the real source files, so the agent must first read the actual file and adapt signatures (marked `# VERIFY`) instead of pasting blindly.

---

## 0. Order of work and risk

| Phase | Goal | Risk | Breaks existing data/tokens? |
|---|---|---|---|
| 1 | Environment config + dependencies | Low | Yes: JWT secrets change, users re-login |
| 2 | Backend foundation: errors, responses, logging, auth utils | Low | No |
| 3 | Critical bug fixes (OCR trigger, purchase batch, dead-stock route, model imports) | Medium | No |
| 4 | Migrations (Flask-Migrate), Supplier, SaleItem | **High** | Yes: schema change, back up DB first |
| 5 | Service layer extraction (routes become thin) | Medium | No |
| 6 | Notifications, replenishment POST, payment abstraction | Medium | No |
| 7 | Frontend foundation: env, HTTP client, services layer | Medium | No |
| 8 | Frontend state management + hooks + shared components | Medium | No |
| 9 | Dead/duplicate code removal | Low | No |
| 10 | Tests, lint, docs | Low | No |

Before Phase 1: `pg_dump msms_db > backup_before_refactor.sql` and `git checkout -b refactor/phase-1-config`.

---

## 1. Naming conventions (adopt before touching code)

| Thing | Convention | Example |
|---|---|---|
| Python files/modules | `snake_case`; suffix by role | `purchase_service.py`, `dead_stock_routes.py` |
| Python classes | `PascalCase` | `PurchaseService`, `InsufficientStockError` |
| Python functions/vars | `snake_case`, verbs for functions | `receive_purchase()` |
| Constants | `UPPER_SNAKE_CASE` in `constants.py` | `ORDER_STATUS_APPROVED` |
| DB tables | plural `snake_case` (keep existing) | `medicine_batches` |
| JSON API keys | `snake_case` everywhere | `medicine_id`, `exp_date` |
| URLs | `kebab-case`, plural nouns (keep existing paths for compatibility) | `/api/staff/online-orders` |
| React components | `PascalCase.jsx` | `MedicineTable.jsx` |
| Hooks | `useXxx.js` | `useMedicines.js` |
| Frontend services | `xxx.service.js` | `medicine.service.js` |
| Stores | `xxxStore.js` | `authStore.js` |
| localStorage keys | centralized in `config/storageKeys.js` | `TOKEN_KEYS.staff` |

Do not rename `Medicine.price`, existing route URLs, or token keys in this effort. Rename only internal modules and symbols.

---

## Phase 1: Separate environment config from code

### 1.1 Backend `.env.example` (commit this, never commit `.env`)

```env
# backend/.env.example
FLASK_ENV=development            # development | production | testing
DATABASE_URL=postgresql://postgres:change_me@localhost/msms_db

# Separate secrets for the two portals (generate: python -c "import secrets;print(secrets.token_hex(32))")
SECRET_KEY=
STAFF_JWT_SECRET_KEY=
CUSTOMER_JWT_SECRET_KEY=
JWT_EXPIRY_HOURS=24

CORS_ORIGINS=http://localhost:3000,http://localhost:5000

UPLOAD_ROOT=uploads
MAX_UPLOAD_MB=5

# OCR
TESSERACT_CMD=                   # e.g. C:\Program Files\Tesseract-OCR\tesseract.exe
OCR_ALLOW_MOCK=false             # true only in development

# Notifications
NOTIFIER_BACKEND=console         # console | smtp
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
MAIL_FROM=no-reply@mediflow.local

# Chatbot artifacts
CHATBOT_ARTIFACT_DIR=chatbot/artifacts
```

### 1.2 `backend/config.py`

```python
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _csv(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


class BaseConfig:
    ENV = os.getenv("FLASK_ENV", "development")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    CORS_ORIGINS = _csv("CORS_ORIGINS", "http://localhost:3000")
    JWT_EXPIRY = timedelta(hours=int(os.getenv("JWT_EXPIRY_HOURS", "24")))

    UPLOAD_ROOT = os.getenv("UPLOAD_ROOT", "uploads")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "5")) * 1024 * 1024

    TESSERACT_CMD = os.getenv("TESSERACT_CMD") or None
    OCR_ALLOW_MOCK = os.getenv("OCR_ALLOW_MOCK", "false").lower() == "true"

    NOTIFIER_BACKEND = os.getenv("NOTIFIER_BACKEND", "console")
    SMTP_HOST = os.getenv("SMTP_HOST")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
    MAIL_FROM = os.getenv("MAIL_FROM", "no-reply@mediflow.local")

    CHATBOT_ARTIFACT_DIR = os.getenv("CHATBOT_ARTIFACT_DIR", "chatbot/artifacts")


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "postgresql://postgres:1234@localhost/msms_db")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret")
    STAFF_JWT_SECRET_KEY = os.getenv("STAFF_JWT_SECRET_KEY", "dev-only-staff-secret")
    CUSTOMER_JWT_SECRET_KEY = os.getenv("CUSTOMER_JWT_SECRET_KEY", "dev-only-customer-secret")


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = _required("DATABASE_URL")
    SECRET_KEY = _required("SECRET_KEY")
    STAFF_JWT_SECRET_KEY = _required("STAFF_JWT_SECRET_KEY")
    CUSTOMER_JWT_SECRET_KEY = _required("CUSTOMER_JWT_SECRET_KEY")
    OCR_ALLOW_MOCK = False  # never silently fake OCR in production


class TestingConfig(DevelopmentConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")


CONFIG_BY_ENV = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config():
    return CONFIG_BY_ENV.get(os.getenv("FLASK_ENV", "development"), DevelopmentConfig)
```

Notes:
- The old default DB password `1234` and `'your-secret-key-here'` must not exist in production code paths. The dev-only defaults above are acceptable but production hard-fails on missing values.
- Staff and customer JWT secrets stay **separate** (CLAUDE.md rule). Both are now read from config and not hardcoded. Existing tokens will be invalid after deploy.

### 1.3 Update `requirements.txt`

```txt
python-dotenv==1.0.0
Flask-Migrate==4.0.5
pytesseract==0.3.10
opencv-python-headless==4.8.1.78
Pillow==10.0.1
joblib==1.3.2
pytest==7.4.3
ruff==0.4.4
vulture==2.11
```

Add a `README` section: install the Tesseract binary (Windows installer, or `apt install tesseract-ocr`), then set `TESSERACT_CMD`.

### 1.4 `app.py` factory uses config

```python
# backend/app.py
from flask import Flask
from flask_cors import CORS
from flask_migrate import Migrate

from config import get_config
from models import db
from errors import register_error_handlers
from logging_config import configure_logging

migrate = Migrate()


def create_app(config_object=None):
    app = Flask(__name__)
    app.config.from_object(config_object or get_config())

    configure_logging(app)
    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app, origins=app.config["CORS_ORIGINS"])

    register_blueprints(app)
    register_error_handlers(app)
    return app


def register_blueprints(app):
    # VERIFY: keep the exact existing url_prefix values from the current app.py
    from routes.auth_routes import auth_bp
    from routes.medicine_routes import medicine_bp
    from routes.sales_routes import sales_bp
    from routes.purchase_routes import purchase_bp
    from routes.report_routes import report_bp
    from routes.admin_routes import admin_bp
    from routes.staff_order_routes import staff_order_bp
    from routes.demand_routes import demand_bp
    from routes.replenishment_routes import replenishment_bp
    from routes.expiry_routes import expiry_bp
    from routes.dead_stock_routes import dead_stock_bp          # new (Phase 3)
    from routes.customer_auth_routes import customer_auth_bp
    from routes.customer_product_routes import customer_product_bp
    from routes.customer_cart_routes import customer_cart_bp
    from routes.customer_order_routes import customer_order_bp
    from routes.chatbot_routes_v2 import chatbot_v2_bp
    from routes.chatbot_training_routes import chatbot_training_bp

    for bp in (auth_bp, medicine_bp, sales_bp, purchase_bp, report_bp, admin_bp,
               staff_order_bp, demand_bp, replenishment_bp, expiry_bp, dead_stock_bp,
               customer_auth_bp, customer_product_bp, customer_cart_bp,
               customer_order_bp, chatbot_v2_bp, chatbot_training_bp):
        app.register_blueprint(bp)


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000)
```

### 1.5 Frontend env

```env
# frontend/.env.example
REACT_APP_API_BASE_URL=http://localhost:5000/api
REACT_APP_UPLOADS_BASE_URL=http://localhost:5000/uploads
```

```js
// frontend/src/config/env.js
const required = (name) => {
  const value = process.env[name];
  if (!value) throw new Error(`Missing env var ${name}`);
  return value;
};

export const ENV = Object.freeze({
  API_BASE_URL: required('REACT_APP_API_BASE_URL'),
  UPLOADS_BASE_URL: required('REACT_APP_UPLOADS_BASE_URL'),
});
```

```js
// frontend/src/config/storageKeys.js
export const STORAGE_KEYS = Object.freeze({
  staffToken: 'token',          // unchanged
  staffUser: 'user',            // unchanged
  customerToken: 'customerToken', // unchanged
});
```

Add `.env` to `.gitignore`. Search both codebases for `localhost:5000` and replace every hardcoded URL with `ENV.*`.

**Agent prompt (Phase 1):** *"Read backend/config.py, app.py, requirements.txt and all files that reference SECRET_KEY, JWT_SECRET_KEY, localhost:5000 or DATABASE_URL. Implement the env-based config in IMPLEMENTATION_PLAN.md section 1 exactly, convert app.py to a factory using get_config(), and replace every hardcoded URL/secret. Do not change route URLs or JWT payload shapes. Show me a diff summary."*

---

## Phase 2: Backend foundation (error handling, responses, auth utilities)

### 2.1 `backend/errors.py` (single error system)

```python
import logging
from flask import jsonify
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import HTTPException

from models import db

logger = logging.getLogger(__name__)


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message: str, *, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(AppError):
    status_code, code = 400, "validation_error"


class AuthenticationError(AppError):
    status_code, code = 401, "authentication_error"


class PermissionDeniedError(AppError):
    status_code, code = 403, "permission_denied"


class NotFoundError(AppError):
    status_code, code = 404, "not_found"


class ConflictError(AppError):
    status_code, code = 409, "conflict"


class InsufficientStockError(AppError):  # VERIFY: reuse/replace the existing class in inventory_service.py
    status_code, code = 409, "insufficient_stock"


def error_payload(code: str, message: str, details: dict | None = None):
    return {"success": False, "error": {"code": code, "message": message, "details": details or {}}}


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        db.session.rollback()
        return jsonify(error_payload(err.code, err.message, err.details)), err.status_code

    @app.errorhandler(IntegrityError)
    def handle_integrity(err):
        db.session.rollback()
        logger.warning("Integrity error: %s", err.orig)
        return jsonify(error_payload("conflict", "Operation conflicts with existing data")), 409

    @app.errorhandler(SQLAlchemyError)
    def handle_db(err):
        db.session.rollback()
        logger.exception("Database error")
        return jsonify(error_payload("database_error", "A database error occurred")), 500

    @app.errorhandler(HTTPException)
    def handle_http(err: HTTPException):
        return jsonify(error_payload(err.name.lower().replace(" ", "_"), err.description)), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        db.session.rollback()
        logger.exception("Unhandled exception")
        return jsonify(error_payload("internal_error", "Something went wrong")), 500
```

Compatibility: the frontend currently reads whatever shape the routes return (probably `{"error": "..."}`). The frontend error normalizer in Phase 7 accepts both old and new shapes, so migrate route by route.

### 2.2 `backend/utils/responses.py` and `validation.py`

```python
# backend/utils/responses.py
from flask import jsonify


def ok(data=None, *, status=200, **extra):
    body = {"success": True, "data": data}
    body.update(extra)
    return jsonify(body), status


def created(data=None, **extra):
    return ok(data, status=201, **extra)
```

```python
# backend/utils/validation.py
from flask import request
from errors import ValidationError


def get_json_body(required: tuple[str, ...] = ()) -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ValidationError("Request body must be valid JSON")
    missing = [f for f in required if body.get(f) in (None, "")]
    if missing:
        raise ValidationError("Missing required fields", details={"fields": missing})
    return body


def positive_int(value, field: str) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be an integer")
    if n <= 0:
        raise ValidationError(f"{field} must be greater than 0")
    return n
```

### 2.3 Unified JWT/auth utilities (removes duplicated decorator logic)

Staff and customer remain **separate secrets and decorators**, but share one implementation.

```python
# backend/auth/jwt_utils.py
from datetime import datetime, timezone
import jwt
from flask import current_app, request
from errors import AuthenticationError


def encode_token(payload: dict, secret_key_name: str) -> str:
    claims = {**payload, "exp": datetime.now(timezone.utc) + current_app.config["JWT_EXPIRY"]}
    return jwt.encode(claims, current_app.config[secret_key_name], algorithm="HS256")


def decode_token(token: str, secret_key_name: str) -> dict:
    try:
        return jwt.decode(token, current_app.config[secret_key_name], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise AuthenticationError("Token has expired")
    except jwt.InvalidTokenError:
        raise AuthenticationError("Invalid token")


def bearer_token_from_request() -> str:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise AuthenticationError("Missing or malformed Authorization header")
    return header.split(" ", 1)[1]
```

```python
# backend/auth/decorators.py
from functools import wraps
from errors import AuthenticationError, PermissionDeniedError
from auth.jwt_utils import bearer_token_from_request, decode_token
from models.user import User
from models.customer import Customer


def token_required(fn):            # staff, injects current_user
    @wraps(fn)
    def wrapper(*args, **kwargs):
        claims = decode_token(bearer_token_from_request(), "STAFF_JWT_SECRET_KEY")
        user = User.query.get(claims.get("user_id"))
        if not user:
            raise AuthenticationError("User no longer exists")
        return fn(user, *args, **kwargs)   # VERIFY: keep the existing injection style (positional vs kwarg)
    return wrapper


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(current_user, *args, **kwargs):
            if current_user.role.role_name not in roles:
                raise PermissionDeniedError("Insufficient role")
            return fn(current_user, *args, **kwargs)
        return wrapper
    return decorator


def customer_token_required(fn):   # customer, injects current_customer
    @wraps(fn)
    def wrapper(*args, **kwargs):
        claims = decode_token(bearer_token_from_request(), "CUSTOMER_JWT_SECRET_KEY")
        customer = Customer.query.get(claims.get("customer_id"))
        if not customer or not customer.is_active:
            raise AuthenticationError("Customer account unavailable")
        return fn(customer, *args, **kwargs)
    return wrapper
```

Then `auth_routes.py` and `customer_auth_routes.py` import from `auth.decorators` and use `encode_token(...)`. Delete their local copies of the decorators.

### 2.4 Logging

```python
# backend/logging_config.py
import logging
from logging.handlers import RotatingFileHandler
import os


def configure_logging(app):
    level = logging.DEBUG if app.debug else logging.INFO
    fmt = logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
    stream = logging.StreamHandler()
    stream.setFormatter(fmt)
    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(stream)
    if not app.debug:
        os.makedirs("logs", exist_ok=True)
        fh = RotatingFileHandler("logs/mediflow.log", maxBytes=2_000_000, backupCount=5)
        fh.setFormatter(fmt)
        root.addHandler(fh)
```

### 2.5 Constants (kills magic strings)

```python
# backend/constants.py
class OrderStatus:
    PENDING_REVIEW = "Pending Review"
    APPROVED = "Approved"
    PROCESSING = "Processing"
    OUT_FOR_DELIVERY = "Out for Delivery"
    DELIVERED = "Delivered"
    REJECTED = "Rejected"
    CANCELLED = "Cancelled"

class PrescriptionStatus:
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"

class PurchaseStatus:
    PENDING = "Pending"
    RECEIVED = "Received"
    CANCELLED = "Cancelled"

class BatchStatus:
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    DEPLETED = "DEPLETED"
    UNKNOWN_EXPIRY = "UNKNOWN_EXPIRY"

class Role:
    ADMIN = "Admin"
    MANAGER = "Manager"
    STAFF = "Staff"
```

**Agent prompt (Phase 2):** *"Create errors.py, utils/responses.py, utils/validation.py, auth/jwt_utils.py, auth/decorators.py, logging_config.py, constants.py exactly as in section 2. Replace every `except Exception` that returns a 500 in routes/*.py with raising the right AppError, and delete route-local copies of token decorators. Replace magic status strings with constants.py. Keep response shapes backward compatible until the frontend is migrated."*

---

## Phase 3: Critical fixes

### 3.1 Register all models (Gap: models not imported, OCR tables not created)

```python
# backend/models/__init__.py
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Import every model so create_all() / Alembic autogenerate see them
from models.user import Role, User            # noqa: E402,F401
from models.medicine import Company, Medicine # noqa: E402,F401
from models.sale import Sale                  # noqa: E402,F401
from models.purchase import Purchase          # noqa: E402,F401
from models.customer import Customer, CartItem  # noqa: E402,F401
from models.order import Order, OrderItem, OrderStatusHistory  # noqa: E402,F401
from models.batch import MedicineBatch, SaleBatchAllocation, OrderBatchAllocation  # noqa: E402,F401
from models.chatbot_kb import ChatbotKB, ChatbotLog  # noqa: E402,F401
from models.prescription_ocr import PrescriptionOCRResult, PrescriptionMedicineExtraction  # noqa: E402,F401
```

### 3.2 Fix: OCR never triggered

```python
# backend/services/ocr_service.py
import logging
import threading
from flask import current_app
from models import db
from models.prescription_ocr import PrescriptionOCRResult

logger = logging.getLogger(__name__)


def start_ocr_async(order_id: int, file_path: str) -> None:
    """Fire-and-forget OCR. Never raises into the request cycle."""
    app = current_app._get_current_object()

    def _run():
        with app.app_context():
            try:
                from ocr_engine import process_prescription_ocr   # VERIFY signature
                process_prescription_ocr(order_id, file_path)
            except Exception:
                logger.exception("OCR failed for order %s", order_id)
                db.session.rollback()
                result = PrescriptionOCRResult.query.filter_by(order_id=order_id).first()
                if result is None:
                    result = PrescriptionOCRResult(order_id=order_id)
                    db.session.add(result)
                result.processing_status = "FAILED"
                db.session.commit()

    threading.Thread(target=_run, name=f"ocr-order-{order_id}", daemon=True).start()
```

In `customer_order_routes.py`, **after** `db.session.commit()` of the order:

```python
if order.requires_prescription and order.prescription_file_path:
    start_ocr_async(order.order_id, order.prescription_file_path)
```

The call must be after commit, or the thread can't see the order row.

Also in `ocr_engine.py`: replace the silent mock fallback.

```python
# ocr_engine.py (top)
from flask import current_app
import pytesseract

def _configure_tesseract():
    cmd = current_app.config.get("TESSERACT_CMD")
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    try:
        pytesseract.get_tesseract_version()
    except pytesseract.TesseractNotFoundError:
        if current_app.config.get("OCR_ALLOW_MOCK"):
            current_app.logger.warning("Tesseract not found. Using MOCK OCR (dev only).")
            return False
        raise RuntimeError("Tesseract binary not found. Set TESSERACT_CMD or install it.")
    return True
```

### 3.3 Fix: Purchase Pending → Received doesn't create a batch

Both `create_purchase` (when created as Received) and `update_purchase_status` must go through one service function, which also removes duplicate logic.

```python
# backend/services/purchase_service.py
from datetime import date
from models import db
from models.medicine import Medicine
from models.purchase import Purchase
from models.batch import MedicineBatch
from constants import PurchaseStatus, BatchStatus
from errors import NotFoundError, ValidationError, ConflictError


class PurchaseService:
    @staticmethod
    def _create_batch(purchase: Purchase, medicine: Medicine, batch_info: dict) -> MedicineBatch:
        exp_date = batch_info.get("exp_date") or medicine.exp_date
        status = BatchStatus.ACTIVE if exp_date else BatchStatus.UNKNOWN_EXPIRY
        if exp_date and exp_date < date.today():
            status = BatchStatus.EXPIRED
        batch = MedicineBatch(
            medicine_id=medicine.medicine_id,
            batch_no=batch_info.get("batch_no") or purchase.invoice_no or f"PUR-{purchase.purchase_id}",
            mfg_date=batch_info.get("mfg_date"),
            exp_date=exp_date,
            quantity=purchase.quantity,
            status=status,
        )
        db.session.add(batch)
        return batch

    @classmethod
    def receive(cls, purchase: Purchase, batch_info: dict | None = None) -> Purchase:
        if purchase.status == PurchaseStatus.RECEIVED:
            raise ConflictError("Purchase already received")
        if purchase.status == PurchaseStatus.CANCELLED:
            raise ConflictError("Cancelled purchase cannot be received")

        medicine = Medicine.query.with_for_update().get(purchase.medicine_id)
        if not medicine:
            raise NotFoundError("Medicine not found")

        cls._create_batch(purchase, medicine, batch_info or {})
        medicine.quantity = (medicine.quantity or 0) + purchase.quantity
        purchase.status = PurchaseStatus.RECEIVED
        return purchase

    @classmethod
    def update_status(cls, purchase_id: int, new_status: str, batch_info: dict | None = None) -> Purchase:
        purchase = Purchase.query.get(purchase_id)
        if not purchase:
            raise NotFoundError("Purchase not found")
        if new_status == PurchaseStatus.RECEIVED:
            cls.receive(purchase, batch_info)
        elif new_status in (PurchaseStatus.PENDING, PurchaseStatus.CANCELLED):
            if purchase.status == PurchaseStatus.RECEIVED:
                raise ConflictError("Received purchases cannot be reverted")
            purchase.status = new_status
        else:
            raise ValidationError(f"Unknown status: {new_status}")
        db.session.commit()
        return purchase
```

Route (thin):

```python
@purchase_bp.route("/<int:purchase_id>/status", methods=["PUT"])
@token_required
@role_required(Role.ADMIN, Role.MANAGER)   # VERIFY existing permission
def update_status(current_user, purchase_id):
    body = get_json_body(required=("status",))
    batch_info = {k: body.get(k) for k in ("batch_no", "mfg_date", "exp_date")}  # parse ISO dates here
    purchase = PurchaseService.update_status(purchase_id, body["status"], batch_info)
    return ok(purchase.to_dict())   # VERIFY to_dict exists
```

Frontend: when marking a purchase "Received", prompt for batch no / expiry via `showPrompt` or a small modal (Phase 8).

**One-off data repair** (existing received purchases without batches): write `scripts/backfill_batches.py` that, for each medicine where `medicine.quantity > SUM(active batch quantity)`, creates a batch with status `UNKNOWN_EXPIRY` for the difference. Run it once, review the output, and commit it with a dry-run flag.

### 3.4 Fix: Dead-stock route 404

```python
# backend/routes/dead_stock_routes.py
from flask import Blueprint, request
from auth.decorators import token_required, role_required
from constants import Role
from services.dead_stock_service import DeadStockAnalyzer   # VERIFY class and method names
from utils.responses import ok
from utils.validation import positive_int

dead_stock_bp = Blueprint("dead_stock", __name__, url_prefix="/api/inventory/dead-stock")
# VERIFY: frontend DeadStockAnalytics.jsx calls this path. Match whatever URL it already uses.


@dead_stock_bp.route("", methods=["GET"])
@token_required
@role_required(Role.ADMIN, Role.MANAGER)
def get_dead_stock(current_user):
    days = positive_int(request.args.get("days", 90), "days")
    report = DeadStockAnalyzer.analyze(days=days)   # VERIFY
    return ok(report)
```

Open `DeadStockAnalytics.jsx`, find the endpoint it calls, and make `url_prefix` match it exactly. Registered already in section 1.4.

### 3.5 Fix: `/customer/orders/:orderId` route

```jsx
// App.js (route table excerpt)
<Route path="/customer/orders" element={<CustomerDashboard />} />
<Route path="/customer/orders/:orderId" element={<OrderDetails />} />        {/* new */}
<Route path="/customer/orders/:orderId/track" element={<OrderTracking />} />
```

Create `OrderDetails.jsx` as a presentational page driven by `useOrder(orderId)` (Phase 8).

**Agent prompt (Phase 3):** *"Implement section 3 in IMPLEMENTATION_PLAN.md. First read ocr_engine.py, purchase_routes.py, customer_order_routes.py, dead_stock_service.py and DeadStockAnalytics.jsx; adapt every `# VERIFY` to the real signatures. After each fix, show how I can test it manually."*

---

## Phase 4: Migrations, Supplier, multi-item Sale

> Back up the DB first. Replace ad-hoc scripts with one migration history.

### 4.1 Adopt Flask-Migrate

```bash
cd backend
export FLASK_APP=app:create_app          # Windows PowerShell: $env:FLASK_APP="app:create_app"
flask db init
flask db migrate -m "baseline"
# EXISTING database: do not run the baseline's create statements. Mark it applied:
flask db stamp head
```

For **fresh installs** the setup becomes:

```bash
flask db upgrade
python init_db.py            # roles + admin + chatbot KB seed (see 4.4)
python seed_pharmacy_catalog.py
```

After this works, delete `create_ocr_tables.py`, `migrate_batches.py`, and the `create_all` instruction from the docs (Phase 9).

### 4.2 Supplier model

```python
# backend/models/supplier.py
from datetime import datetime
from models import db


class Supplier(db.Model):
    __tablename__ = "suppliers"

    supplier_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(50))
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    lead_time_days = db.Column(db.Integer, default=5)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
```

Migration plan (safe because `supplier_id` is currently a plain int that was "company_id reused"):

```python
# in the generated Alembic revision, upgrade():
op.create_table("suppliers", ...)  # as generated

# 1. Backfill suppliers from companies using the SAME ids so existing purchases stay valid
op.execute("""
    INSERT INTO suppliers (supplier_id, name, contact, address, lead_time_days, is_active, created_at)
    SELECT company_id, name, contact, address, COALESCE(lead_time_days, 5), TRUE, NOW()
    FROM companies
""")
op.execute("SELECT setval(pg_get_serial_sequence('suppliers','supplier_id'), (SELECT COALESCE(MAX(supplier_id),1) FROM suppliers))")

# 2. Handle orphans: any purchases.supplier_id with no matching supplier
op.execute("""
    INSERT INTO suppliers (supplier_id, name, is_active, created_at)
    SELECT DISTINCT p.supplier_id, 'Unknown supplier ' || p.supplier_id, TRUE, NOW()
    FROM purchases p
    WHERE p.supplier_id IS NOT NULL
      AND p.supplier_id NOT IN (SELECT supplier_id FROM suppliers)
""")

# 3. Only now add the FK
op.create_foreign_key("fk_purchases_supplier", "purchases", "suppliers", ["supplier_id"], ["supplier_id"])
```

Then add `supplier_routes.py` (`/api/suppliers`, CRUD, Admin/Manager) and update `purchase.py`: `supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.supplier_id"))`. Replenishment then uses `Supplier.lead_time_days` (fall back to `Company.lead_time_days`).

### 4.3 Multi-item Sale (SaleItem)

Strategy: **expand/contract**. Add the new structure, keep the old columns until the frontend POS is migrated, and then drop them.

```python
# backend/models/sale.py
class Sale(db.Model):
    __tablename__ = "sales"
    sale_id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100))
    total = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    cashier_id = db.Column(db.Integer, db.ForeignKey("users.user_id"))  # fixes missing cashier
    payment_method = db.Column(db.String(50), default="Cash")
    date = db.Column(db.DateTime, default=datetime.utcnow)

    # DEPRECATED (expand phase): kept so old rows/queries still work. Remove in the contract migration.
    medicine_id = db.Column(db.Integer, db.ForeignKey("medicines.medicine_id"), nullable=True)
    quantity = db.Column(db.Integer, nullable=True)
    price = db.Column(db.Numeric(10, 2), nullable=True)

    items = db.relationship("SaleItem", backref="sale", cascade="all, delete-orphan")


class SaleItem(db.Model):
    __tablename__ = "sale_items"
    sale_item_id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.sale_id"), nullable=False)
    medicine_id = db.Column(db.Integer, db.ForeignKey("medicines.medicine_id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
```

Data migration (backfill):

```sql
INSERT INTO sale_items (sale_id, medicine_id, quantity, unit_price, subtotal)
SELECT sale_id, medicine_id, quantity, price, total FROM sales WHERE medicine_id IS NOT NULL;
```

`SaleBatchAllocation.sale_id` currently points at a sale. Add a nullable `sale_item_id` column to it and backfill it with the matching item, then make `allocate_stock_fefo` accept a `sale_item`. Keep `sale_id` until the contract step.

Replace every query that reads `Sale.medicine_id` / `Sale.quantity` (replenishment, demand, reports, dead stock) with a join through `SaleItem`. Search with `grep -rn "Sale\.medicine_id\|Sale\.quantity" backend/`. During the transition use a single helper so the logic lives in one place:

```python
# backend/services/sales_query.py
from sqlalchemy import func
from models import db
from models.sale import Sale, SaleItem


def units_sold_by_medicine(since):
    return (db.session.query(SaleItem.medicine_id, func.sum(SaleItem.quantity).label("units"))
            .join(Sale, Sale.sale_id == SaleItem.sale_id)
            .filter(Sale.date >= since)
            .group_by(SaleItem.medicine_id))
```

Sale creation service (single transaction, all-or-nothing):

```python
# backend/services/sales_service.py
from decimal import Decimal
from models import db
from models.medicine import Medicine
from models.sale import Sale, SaleItem
from services.inventory_service import InventoryService
from errors import ValidationError, NotFoundError


class SalesService:
    @staticmethod
    def create_sale(cashier_id: int, customer_name: str | None, items: list[dict]) -> Sale:
        if not items:
            raise ValidationError("A sale needs at least one item")

        sale = Sale(customer_name=customer_name, cashier_id=cashier_id, total=Decimal("0"))
        db.session.add(sale)
        db.session.flush()

        total = Decimal("0")
        for raw in items:
            medicine = Medicine.query.get(raw.get("medicine_id"))
            if not medicine:
                raise NotFoundError(f"Medicine {raw.get('medicine_id')} not found")
            qty = int(raw.get("quantity", 0))
            if qty <= 0:
                raise ValidationError("Quantity must be positive", details={"medicine_id": medicine.medicine_id})

            item = SaleItem(sale_id=sale.sale_id, medicine_id=medicine.medicine_id, quantity=qty,
                            unit_price=medicine.price, subtotal=medicine.price * qty)
            db.session.add(item)
            db.session.flush()
            InventoryService.allocate_stock_fefo(medicine.medicine_id, qty, sale_item=item)  # VERIFY adapt signature
            total += item.subtotal

        sale.total = total
        db.session.commit()
        return sale
```

Roll back on any error: the global `AppError` handler does `db.session.rollback()`.

Invoice: rewrite the PDF generator in `services/invoice_service.py` with header (pharmacy name/address from config), item table, totals, and optional GST (config `GST_PERCENT`, default 0, with GSTIN env `PHARMACY_GSTIN`). Add those to `.env.example`.

### 4.4 Seed chatbot KB during init

```python
# backend/init_db.py (additions)
from chatbot.loader import seed_chatbot_kb   # refactor loader.py to expose this function, idempotent upsert by drug_id
...
seed_chatbot_kb()
```

**Agent prompt (Phase 4):** *"Set up Flask-Migrate and stamp the existing DB. Then implement Supplier and SaleItem using the expand/contract strategy in section 4. Write each Alembic migration by hand-reviewing the autogenerated one, include the backfill SQL, and provide the downgrade. Do not drop any old column. Update replenishment, demand, report, and dead-stock queries to use SaleItem through services/sales_query.py."*

---

## Phase 5: Service layer: routes become thin

Rule: **routes only parse input, call a service, and format output.** Services contain business rules, take plain arguments (not `request`), and do not return Flask responses.

Target layout:

```
backend/
  auth/            jwt_utils.py, decorators.py
  services/
    inventory_service.py     (exists)
    purchase_service.py      (Phase 3)
    sales_service.py         (Phase 4)
    order_service.py         place, cancel, status transitions, OTP, prescription review
    cart_service.py
    customer_service.py      register/login/profile
    replenishment_service.py predictions + create purchase orders
    report_service.py
    invoice_service.py
    notification_service.py
    ocr_service.py
    dead_stock_service.py    (exists)
  routes/                    thin only
  utils/                     responses.py, validation.py, pagination.py, files.py
```

Order status state machine (replace scattered if/else in `staff_order_routes.py`):

```python
# backend/services/order_service.py
import secrets
from datetime import datetime
from models import db
from models.order import Order, OrderStatusHistory
from constants import OrderStatus, PrescriptionStatus
from errors import ValidationError, ConflictError, NotFoundError
from services.notification_service import notifier

ALLOWED_TRANSITIONS = {
    OrderStatus.PENDING_REVIEW: {OrderStatus.APPROVED, OrderStatus.PROCESSING, OrderStatus.REJECTED, OrderStatus.CANCELLED},
    OrderStatus.APPROVED: {OrderStatus.PROCESSING, OrderStatus.CANCELLED},
    OrderStatus.PROCESSING: {OrderStatus.OUT_FOR_DELIVERY, OrderStatus.CANCELLED},
    OrderStatus.OUT_FOR_DELIVERY: {OrderStatus.DELIVERED},
}


class OrderService:
    @staticmethod
    def change_status(order_id: int, new_status: str, staff_id: int, notes: str | None = None,
                      otp: str | None = None) -> Order:
        order = Order.query.get(order_id)
        if not order:
            raise NotFoundError("Order not found")

        if new_status not in ALLOWED_TRANSITIONS.get(order.status, set()):
            raise ConflictError(f"Cannot move order from '{order.status}' to '{new_status}'")

        if new_status == OrderStatus.OUT_FOR_DELIVERY:
            order.delivery_otp = f"{secrets.randbelow(10000):04d}"       # secrets, not random
            notifier.send_delivery_otp(order)
        if new_status == OrderStatus.DELIVERED:
            if not otp or otp != order.delivery_otp:
                raise ValidationError("Invalid delivery OTP")

        order.status = new_status
        order.updated_at = datetime.utcnow()
        db.session.add(OrderStatusHistory(order_id=order.order_id, status=new_status,
                                          changed_by=staff_id, notes=notes))
        db.session.commit()
        return order
```

Mandatory pass: for each route file, move DB logic into the matching service, add a `to_dict()` on each model (or a `schemas.py`), and delete in-route `try/except` blocks that return `str(e)` to clients (information leak).

**Agent prompt (Phase 5):** *"One route file at a time, move business logic into services/ as described in section 5, keep URLs and response fields unchanged, and add a pytest test per extracted service function before refactoring. Start with staff_order_routes.py and customer_order_routes.py."*

---

## Phase 6: Notifications, replenishment orders, payments

### 6.1 Notification service (pluggable, config-driven)

```python
# backend/services/notification_service.py
import logging
import smtplib
from abc import ABC, abstractmethod
from email.message import EmailMessage
from flask import current_app

logger = logging.getLogger(__name__)


class BaseNotifier(ABC):
    @abstractmethod
    def send(self, to: str, subject: str, body: str) -> None: ...

    def send_delivery_otp(self, order):
        self._safe(order.customer.email, "Your delivery OTP",
                   f"Your OTP for order #{order.order_id} is {order.delivery_otp}. Share it only with the delivery person.")

    def send_order_status(self, order):
        self._safe(order.customer.email, f"Order #{order.order_id} update",
                   f"Your order status is now: {order.status}")

    def _safe(self, to, subject, body):
        try:
            self.send(to, subject, body)
        except Exception:
            logger.exception("Notification failed for %s", to)   # never fail the business operation


class ConsoleNotifier(BaseNotifier):
    def send(self, to, subject, body):
        logger.info("[NOTIFY] to=%s subject=%s body=%s", to, subject, body)


class SmtpNotifier(BaseNotifier):
    def send(self, to, subject, body):
        cfg = current_app.config
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = cfg["MAIL_FROM"], to, subject
        msg.set_content(body)
        with smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=10) as s:
            s.starttls()
            s.login(cfg["SMTP_USER"], cfg["SMTP_PASSWORD"])
            s.send_message(msg)


class _NotifierProxy:
    """Resolves the backend lazily so config is read inside an app context."""
    def __getattr__(self, name):
        backend = SmtpNotifier() if current_app.config["NOTIFIER_BACKEND"] == "smtp" else ConsoleNotifier()
        return getattr(backend, name)


notifier = _NotifierProxy()
```

Call `notifier.send_order_status(order)` after placing orders, prescription review, and status change. Also expose the OTP to customers in `OrderTracking` via the order tracking endpoint (customer-authenticated) as an immediate fallback while email isn't configured.

### 6.2 Replenishment → create purchase order

```python
# backend/services/replenishment_service.py (new method)
from models import db
from models.purchase import Purchase
from constants import PurchaseStatus
from errors import ValidationError

@staticmethod
def create_purchase_orders(suggestions: list[dict]) -> list[Purchase]:
    created = []
    for s in suggestions:
        qty = int(s.get("quantity", 0))
        if qty <= 0:
            raise ValidationError("Order quantity must be positive", details={"medicine_id": s.get("medicine_id")})
        purchase = Purchase(
            supplier_id=s["supplier_id"], medicine_id=s["medicine_id"], quantity=qty,
            cost_price=s["cost_price"], total=qty * s["cost_price"],
            status=PurchaseStatus.PENDING,
        )
        db.session.add(purchase)
        created.append(purchase)
    db.session.commit()
    return created
```

```python
# routes/replenishment_routes.py
@replenishment_bp.route("/orders", methods=["POST"])
@token_required
@role_required(Role.ADMIN, Role.MANAGER)
def create_orders(current_user):
    body = get_json_body(required=("suggestions",))
    purchases = ReplenishmentService.create_purchase_orders(body["suggestions"])
    return created([p.to_dict() for p in purchases])
```

### 6.3 Payments: abstraction only

A real gateway (Razorpay/Stripe) requires merchant credentials, so implement only the seam now:

```python
# backend/services/payment_service.py
from abc import ABC, abstractmethod

class PaymentProvider(ABC):
    @abstractmethod
    def create_payment(self, order) -> dict: ...
    @abstractmethod
    def verify_payment(self, payload: dict) -> bool: ...

class CashOnDeliveryProvider(PaymentProvider):
    def create_payment(self, order): return {"status": "PENDING_COD"}
    def verify_payment(self, payload): return True
```

Add `payment_status` to `orders` via migration (`PENDING`, `PAID`, `FAILED`, default `PENDING`). Plug in Razorpay later behind `PAYMENT_PROVIDER` env.

### 6.4 Chatbot persistence

```python
# chatbot/training_system.py (add)
import os, joblib
from flask import current_app

def _artifact_path(name):
    d = current_app.config["CHATBOT_ARTIFACT_DIR"]
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)

def save_model(model, vectorizer):
    joblib.dump({"model": model, "vectorizer": vectorizer}, _artifact_path("intent_clf.joblib"))

def load_model():
    path = _artifact_path("intent_clf.joblib")
    return joblib.load(path) if os.path.exists(path) else None
```

Call `save_model` at the end of retraining and `load_model` on engine start. Add `chatbot/artifacts/` to `.gitignore`.

---

## Phase 7: Frontend foundation (HTTP layer and services)

### 7.1 One HTTP client factory (replaces duplicated `api.js` and `customerApi.js`)

```js
// frontend/src/services/httpClient.js
import axios from 'axios';
import { ENV } from '../config/env';

export class ApiError extends Error {
  constructor(message, { status, code, details } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

// Accepts the new {error:{code,message}} shape AND legacy {error:'...'} / {message:'...'}
const normalizeError = (err) => {
  if (!err.response) {
    return new ApiError('Network error. Check your connection.', { code: 'network_error' });
  }
  const { status, data } = err.response;
  const message =
    data?.error?.message || (typeof data?.error === 'string' ? data.error : null) ||
    data?.message || 'Something went wrong';
  return new ApiError(message, { status, code: data?.error?.code, details: data?.error?.details });
};

export const createHttpClient = ({ getToken, onUnauthorized }) => {
  const client = axios.create({ baseURL: ENV.API_BASE_URL, timeout: 15000 });

  client.interceptors.request.use((config) => {
    const token = getToken();
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
  });

  client.interceptors.response.use(
    (res) => res,
    (err) => {
      const apiError = normalizeError(err);
      if (apiError.status === 401) onUnauthorized?.();
      return Promise.reject(apiError);
    }
  );

  return client;
};
```

```js
// frontend/src/services/clients.js
import { createHttpClient } from './httpClient';
import { STORAGE_KEYS } from '../config/storageKeys';
import { useAuthStore } from '../stores/authStore';
import { useCustomerStore } from '../stores/customerStore';

export const staffApi = createHttpClient({
  getToken: () => useAuthStore.getState().token,
  onUnauthorized: () => useAuthStore.getState().logout(),
});

export const customerApi = createHttpClient({
  getToken: () => useCustomerStore.getState().token,
  onUnauthorized: () => useCustomerStore.getState().logout(),
});
```

Unwrap helper so services work with both old and new response envelopes:

```js
// frontend/src/services/unwrap.js
export const unwrap = (res) => (res.data && 'success' in res.data && 'data' in res.data ? res.data.data : res.data);
```

### 7.2 Domain services (no React, no JSX)

```js
// frontend/src/services/medicine.service.js
import { staffApi } from './clients';
import { unwrap } from './unwrap';

export const medicineService = {
  list: (params) => staffApi.get('/medicines/', { params }).then(unwrap),
  get: (id) => staffApi.get(`/medicines/${id}`).then(unwrap),
  create: (payload) => staffApi.post('/medicines/', payload).then(unwrap),
  update: (id, payload) => staffApi.put(`/medicines/${id}`, payload).then(unwrap),
  remove: (id) => staffApi.delete(`/medicines/${id}`).then(unwrap),
};
```

Create the same for: `auth`, `sales`, `purchase`, `supplier`, `report`, `admin`, `staffOrder`, `demand`, `replenishment`, `expiry`, `deadStock`, `chat` (staff client) and `customerAuth`, `shop`, `cart`, `customerOrder` (customer client). Delete the old `services/auth.js` helpers and any `axios` call made directly inside a component (`grep -rn "axios\|api\.\(get\|post\)" frontend/src/components`).

---

## Phase 8: State management, hooks, shared components

### 8.1 Choice and rationale

| State type | Tool | Why |
|---|---|---|
| Server data (medicines, orders, reports) | **TanStack Query** | caching, loading/error states, invalidation; removes `useEffect + useState + fetch` boilerplate |
| Auth (staff, customer), cart count | **Zustand** | tiny, works outside React (needed by the axios interceptors), persists to localStorage |
| Alerts/confirm/prompt | Keep `AlertContext` | already works, used everywhere |
| Form state | Component-local `useState` (or `react-hook-form` for big forms) | no global state needed |

```bash
cd frontend
npm i @tanstack/react-query zustand
```

### 8.2 Stores

```js
// frontend/src/stores/authStore.js
import { create } from 'zustand';
import { STORAGE_KEYS } from '../config/storageKeys';

const readJson = (key) => {
  try { return JSON.parse(localStorage.getItem(key)); } catch { return null; }
};

export const useAuthStore = create((set) => ({
  token: localStorage.getItem(STORAGE_KEYS.staffToken),
  user: readJson(STORAGE_KEYS.staffUser),

  login: ({ token, user }) => {
    localStorage.setItem(STORAGE_KEYS.staffToken, token);
    localStorage.setItem(STORAGE_KEYS.staffUser, JSON.stringify(user));
    set({ token, user });
  },
  logout: () => {
    localStorage.removeItem(STORAGE_KEYS.staffToken);
    localStorage.removeItem(STORAGE_KEYS.staffUser);
    set({ token: null, user: null });
  },
}));

export const selectIsAdmin = (s) => s.user?.role === 'Admin';
```

```js
// frontend/src/stores/customerStore.js
import { create } from 'zustand';
import { STORAGE_KEYS } from '../config/storageKeys';

export const useCustomerStore = create((set) => ({
  token: localStorage.getItem(STORAGE_KEYS.customerToken),
  customer: null,
  cartCount: 0,

  login: ({ token, customer }) => {
    localStorage.setItem(STORAGE_KEYS.customerToken, token);
    set({ token, customer });
  },
  logout: () => {
    localStorage.removeItem(STORAGE_KEYS.customerToken);
    set({ token: null, customer: null, cartCount: 0 });
  },
  setCartCount: (cartCount) => set({ cartCount }),
}));
```

`AuthContext.js` becomes a thin wrapper (or is deleted and replaced with `useAuthStore`). Keep the exported hook name `useAuth` as a re-export during migration so no component breaks:

```js
// frontend/src/context/AuthContext.js
import { useAuthStore } from '../stores/authStore';
export const useAuth = () => useAuthStore();
```

### 8.3 Query provider and error boundary

```jsx
// frontend/src/index.js (wrap)
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 30_000, retry: 1, refetchOnWindowFocus: false } },
});

root.render(
  <ErrorBoundary>
    <QueryClientProvider client={queryClient}>
      <AlertProvider>
        <App />
      </AlertProvider>
    </QueryClientProvider>
  </ErrorBoundary>
);
```

```jsx
// frontend/src/components/common/ErrorBoundary.jsx
import React from 'react';

export class ErrorBoundary extends React.Component {
  state = { hasError: false };
  static getDerivedStateFromError() { return { hasError: true }; }
  componentDidCatch(error, info) { console.error('UI crash:', error, info); }
  render() {
    if (!this.state.hasError) return this.props.children;
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-4">
        <h1 className="text-xl font-semibold">Something went wrong</h1>
        <button className="px-4 py-2 rounded bg-blue-600 text-white" onClick={() => window.location.reload()}>
          Reload
        </button>
      </div>
    );
  }
}
```

### 8.4 Hooks that hold the logic (components stay presentational)

```js
// frontend/src/hooks/useMedicines.js
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { medicineService } from '../services/medicine.service';
import { useAlert } from '../context/AlertContext';

const KEY = ['medicines'];

export const useMedicines = (filters) =>
  useQuery({ queryKey: [...KEY, filters], queryFn: () => medicineService.list(filters) });

export const useDeleteMedicine = () => {
  const qc = useQueryClient();
  const { showAlert, showConfirm } = useAlert();

  return useMutation({
    mutationFn: async (id) => {
      const confirmed = await showConfirm('Delete medicine', 'This cannot be undone. Continue?');
      if (!confirmed) return null;
      return medicineService.remove(id);
    },
    onSuccess: (res) => {
      if (res !== null) {
        qc.invalidateQueries({ queryKey: KEY });
        showAlert('Deleted', 'Medicine removed', 'success');
      }
    },
    onError: (err) => showAlert('Error', err.message, 'error'),
  });
};
```

Page-level logic for a complex screen (POS) moves to a hook:

```js
// frontend/src/hooks/usePosCart.js
import { useMemo, useState, useCallback } from 'react';

export const usePosCart = () => {
  const [lines, setLines] = useState([]);   // [{ medicine, quantity }]

  const addLine = useCallback((medicine, quantity = 1) => {
    setLines((prev) => {
      const existing = prev.find((l) => l.medicine.medicine_id === medicine.medicine_id);
      if (existing) {
        return prev.map((l) => l === existing ? { ...l, quantity: l.quantity + quantity } : l);
      }
      return [...prev, { medicine, quantity }];
    });
  }, []);

  const setQuantity = useCallback((id, quantity) =>
    setLines((prev) => prev.map((l) => l.medicine.medicine_id === id ? { ...l, quantity } : l)), []);

  const removeLine = useCallback((id) =>
    setLines((prev) => prev.filter((l) => l.medicine.medicine_id !== id)), []);

  const clear = useCallback(() => setLines([]), []);

  const total = useMemo(
    () => lines.reduce((sum, l) => sum + Number(l.medicine.price) * l.quantity, 0),
    [lines]
  );

  return { lines, addLine, setQuantity, removeLine, clear, total };
};
```

`SalesForm.jsx` then only renders: it calls `usePosCart()`, `useMedicines()`, and `useCreateSale()` and has no `axios`, no calculation, and no `localStorage`.

### 8.5 Shared components (extract, then reuse everywhere)

```
frontend/src/components/
  common/
    ErrorBoundary.jsx
    LoadingState.jsx        spinner/skeleton
    EmptyState.jsx
    ErrorState.jsx          message + retry button
    PageHeader.jsx          title + action slot
    StatusBadge.jsx         maps status string → colour (orders, prescriptions, purchases, batches)
    DataTable.jsx           columns config, sorting, pagination
    Modal.jsx
    FormField.jsx           label + input + error text
    ProtectedRoute.jsx      guards for staff / customer / role
    (existing) CustomAlert, ConfirmDialog, PromptDialog, StaffNavbar, CustomerNavbar
  features/
    medicines/  MedicineTable, MedicineForm (shared by Add + Edit), MedicineFilters
    sales/      PosPage, PosCart, PosProductSearch, InvoiceButton
    orders/     OrderList, OrderDetails, OrderStatusStepper, PrescriptionReviewPanel
    inventory/  ExpiryDashboard, DeadStockAnalytics, SmartReplenishment
    shop/       ProductCatalog, ProductCard, CartPage, CheckoutForm
```

Two concrete deduplications to do: `AddMedicine` and `EditMedicine` become one `MedicineForm`; every status colour mapping scattered across components becomes `StatusBadge`.

```jsx
// frontend/src/components/common/StatusBadge.jsx
const STYLES = {
  'Pending Review': 'bg-yellow-100 text-yellow-800',
  Approved: 'bg-green-100 text-green-800',
  Processing: 'bg-blue-100 text-blue-800',
  'Out for Delivery': 'bg-indigo-100 text-indigo-800',
  Delivered: 'bg-green-200 text-green-900',
  Rejected: 'bg-red-100 text-red-800',
  Cancelled: 'bg-gray-200 text-gray-700',
};

export const StatusBadge = ({ status }) => (
  <span className={`px-2 py-1 rounded text-xs font-medium ${STYLES[status] || 'bg-gray-100 text-gray-700'}`}>
    {status}
  </span>
);
```

```jsx
// frontend/src/components/common/ProtectedRoute.jsx
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuthStore } from '../../stores/authStore';
import { useCustomerStore } from '../../stores/customerStore';

export const StaffRoute = ({ roles }) => {
  const { token, user } = useAuthStore();
  const location = useLocation();
  if (!token) return <Navigate to="/login" state={{ from: location }} replace />;
  if (roles && !roles.includes(user?.role)) return <Navigate to="/dashboard" replace />;
  return <Outlet />;
};

export const CustomerRoute = () => {
  const token = useCustomerStore((s) => s.token);
  const location = useLocation();
  return token ? <Outlet /> : <Navigate to="/customer/login" state={{ from: location }} replace />;
};
```

Then `App.js` groups routes under `<Route element={<StaffRoute />}>`, `<Route element={<StaffRoute roles={['Admin']} />}>` for `/admin`, and `<Route element={<CustomerRoute />}>` for the cart, checkout, and orders. Lazy-load heavy pages (`React.lazy`) for Reports, Demand, ExpiryDashboard.

**Agent prompt (Phase 7 and 8):** *"Install @tanstack/react-query and zustand. Create config/, services/httpClient.js, clients.js, unwrap.js and one *.service.js per domain, then stores/, hooks/, and common components exactly as in IMPLEMENTATION_PLAN.md sections 7 and 8. Migrate ONE page at a time (start with MedicineTable → useMedicines, then SalesForm → usePosCart). A component may not import axios or touch localStorage. After each page, run `npm run build` and fix warnings."*

---

## Phase 9: Dead and duplicate code removal

Run tools first, then delete deliberately (never bulk-delete on tool output alone).

```bash
# Backend
cd backend
ruff check . --select F401,F841,F811 --fix        # unused imports/variables/redefinitions
vulture . --min-confidence 80 --exclude migrations,venv > dead_code_report.txt

# Frontend
cd frontend
npx eslint src --ext .js,.jsx --rule '{"no-unused-vars":"warn"}'
npx knip                                            # unused files/exports/dependencies
```

Candidate list from CLAUDE.md (confirm each is unused before deleting):

| Item | Action |
|---|---|
| `routes/chatbot_routes.py` (`/api/chat/old`) and legacy fallback logic | Remove if V2 never falls back to it; otherwise move the fallback into `chatbot/inference_engine.py` |
| `ChatWidget.jsx` (legacy) | Delete; `ChatWidgetV2` is active. Rename to `ChatWidget.jsx` afterwards |
| `create_ocr_tables.py`, `migrate_batches.py` | Delete after Alembic baseline (Phase 4) |
| Duplicate token decorators in `auth_routes.py` / `customer_auth_routes.py` | Removed in Phase 2 |
| `services/api.js` + `services/customerApi.js` + `services/auth.js` | Replaced in Phase 7 |
| `AddMedicine` / `EditMedicine` duplicate form code | Merge into `MedicineForm` |
| Duplicate status-colour maps, date formatters, currency formatters | Move to `utils/format.js` |
| `Sale.medicine_id/quantity/price` | Drop in the contract migration once nothing reads them |
| `CODE_DETAILS.md` | Delete; keep `CLAUDE.md` as the single source of truth and update it as the last step |
| Commented-out blocks, `console.log`, `print()` | Remove or convert to `logger` |

Shared formatters:

```js
// frontend/src/utils/format.js
const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' });
export const formatCurrency = (n) => inr.format(Number(n || 0));
export const formatDate = (d) => (d ? new Date(d).toLocaleDateString('en-IN') : '-');
export const formatDateTime = (d) => (d ? new Date(d).toLocaleString('en-IN') : '-');
```

---

## Phase 10: Tests, lint, docs

### 10.1 Backend tests (pytest)

```python
# backend/tests/conftest.py
import pytest
from app import create_app
from config import TestingConfig
from models import db

@pytest.fixture()
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()
```

```python
# backend/tests/test_purchase_service.py
from datetime import date, timedelta
from models import db
from models.medicine import Medicine
from models.purchase import Purchase
from models.batch import MedicineBatch
from services.purchase_service import PurchaseService

def test_receiving_purchase_creates_batch_and_updates_stock(app):
    med = Medicine(name="Paracetamol", quantity=0, price=10, product_type="OTC")
    db.session.add(med); db.session.commit()
    p = Purchase(supplier_id=1, medicine_id=med.medicine_id, quantity=50,
                 cost_price=5, total=250, status="Pending")
    db.session.add(p); db.session.commit()

    PurchaseService.update_status(p.purchase_id, "Received",
                                  {"batch_no": "B1", "exp_date": date.today() + timedelta(days=365)})

    batch = MedicineBatch.query.filter_by(medicine_id=med.medicine_id).one()
    assert batch.quantity == 50 and batch.status == "ACTIVE"
    assert Medicine.query.get(med.medicine_id).quantity == 50
```

Minimum test set: FEFO allocation order, insufficient stock rollback, purchase receive, order status transitions and OTP, auth decorators (staff token rejected on customer routes and the reverse), multi-item sale atomicity (second item fails → no first item persisted).

Note: some models use PostgreSQL-only types (`JSONB`). Use a test PostgreSQL DB (`TEST_DATABASE_URL`) for those tests.

### 10.2 Frontend tests

`npm i -D @testing-library/react @testing-library/jest-dom`. Test hooks (`usePosCart` totals), `StatusBadge`, `ProtectedRoute` redirects, `httpClient.normalizeError`.

### 10.3 Tooling

```toml
# backend/pyproject.toml
[tool.ruff]
line-length = 100
select = ["E", "F", "I", "N", "B", "UP"]   # N = pep8-naming enforces the conventions in section 1
```

```json
// frontend/.eslintrc.json (extend)
{ "extends": ["react-app"], "rules": { "no-console": ["warn", { "allow": ["error"] }] } }
```

Optional pre-commit hook running `ruff check` and `eslint`.

### 10.4 Docs

Update `CLAUDE.md`: new directory layout, new setup sequence (`flask db upgrade`), env variables, resolved gaps removed from section 9, new conventions. Delete `CODE_DETAILS.md`.

New setup sequence to document:

```bash
cp backend/.env.example backend/.env && cp frontend/.env.example frontend/.env   # fill in secrets
python create_database.py
flask db upgrade
python init_db.py                 # roles, admin, chatbot KB
python seed_pharmacy_catalog.py
python app.py
```

---

## Definition of done (acceptance checklist)

**Config**
- [ ] No secret, DB password, or `localhost` URL in source; production boot fails on missing secrets
- [ ] `.env` ignored; `.env.example` complete for both apps

**Gaps from the analysis**
- [ ] Placing an Rx order creates an OCR result row (COMPLETED or FAILED), never silent
- [ ] Marking a purchase Received creates a `MedicineBatch`, and the Expiry dashboard shows it
- [ ] `/dead-stock` page loads data
- [ ] `/customer/orders/:id` shows order details
- [ ] Fresh install works with only `flask db upgrade` + `init_db.py` (tables for OCR, batches, chatbot all exist, KB seeded)
- [ ] A POS sale with 3 medicines creates 1 `Sale` + 3 `SaleItem` + FEFO allocations; one failing item rolls back everything
- [ ] Replenishment suggestions can create Pending purchases
- [ ] Delivery OTP reaches the customer (email or visible in order tracking)
- [ ] Chatbot model survives a server restart

**Code quality**
- [ ] No route function contains more than parse → service call → respond
- [ ] No component imports axios or touches localStorage
- [ ] Every API error returns the standard error shape, with no stack traces or `str(e)` leaks
- [ ] `ruff`, `vulture` (≥80%), `eslint`, `knip` clean or each remaining finding justified
- [ ] Tests pass for the minimum set in 10.1

---

## Known limits and decisions for you

1. **Payments:** only the abstraction is planned; a real gateway needs your Razorpay/Stripe credentials and a decision on COD vs prepaid.
2. **Breaking change:** rotating JWT secrets logs everyone out once.
3. **Rx flow:** the OCR thread runs in-process. If you deploy with multiple gunicorn workers or need retries, move it to Celery/RQ later. The `start_ocr_async` seam makes that a one-file change.
4. **Response envelope:** the plan migrates to `{success, data}` / `{success:false, error}` gradually. The frontend `unwrap` supports both until the last route is converted.
5. **Sale columns:** dropping `Sale.medicine_id/quantity/price` is deliberately postponed to a final "contract" migration after a full release cycle.
