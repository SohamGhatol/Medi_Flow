# Medi-Flow: Stabilization, Verification and Hardening Plan (Round 2)

Context: Antigravity executed the first plan and rewrote `CLAUDE.md`. That file now **contradicts itself** and makes claims nobody has proven. This plan has one rule: **nothing is "done" until a command output proves it.**

> I have only seen `CLAUDE.md`, not the source. Every item below is "verify, then fix if false". Antigravity must paste real command output as evidence for each item.

---

## 0. Strict working rules for Antigravity (paste at the top of every session)

```
RULES
1. Do not claim anything is done without pasting the command output that proves it.
2. One phase per session. Create branch  stabilize/phase-N  and commit per sub-step.
3. Do NOT edit CLAUDE.md except in Phase 1 and the final step of each phase (docs-only commit).
4. Do not delete a file/function until `grep -rn <symbol> backend frontend/src` shows zero usages; paste the grep.
5. Never drop a column/table or alter existing data without: (a) a backup command, (b) a downgrade() that works, (c) a row-count check before/after.
6. If something in CLAUDE.md disagrees with the code, the CODE wins; report the mismatch, do not "fix" the code to match the doc.
7. Keep API URLs, JWT payload shapes and localStorage keys unchanged unless the phase says otherwise.
8. If blocked or unsure, stop and ask me; do not guess.
```

---

## 1. What is wrong with the updated CLAUDE.md (findings)

### 1.1 Stale sections (document contradicts itself)

| Section | Still says | But Section 3/9 says |
|---|---|---|
| 4 `sales` | single medicine, "No SaleItem model", "No cashier_id" | `SaleItem` exists, multi-item POS |
| 4 `purchases` | `supplier_id` plain int, no Supplier table | `supplier.py` exists, FK to `suppliers` |
| 4 (missing) | no `suppliers`, `sale_items`, `prescription_pages`, payment columns, `medicine_batches.cost_price` | all referenced elsewhere |
| 4 `sale_batch_allocations` | links to `sale_id` | line-item allocation implied |
| 5 routes | `POST /api/sales` "single item"; purchase status "does NOT create batch"; replenishment "no POST"; `/api/chat/old` legacy | all changed; supplier, payment, dead-stock, replenishment/order routes missing from the list |
| 6 routing | `/dead-stock` "backend 404!", `/customer/orders/:orderId` shows list, POS "single item" | `OrderDetails` exists, dead-stock route exists |
| 7 auth | `Config.JWT_SECRET_KEY`, customer default `'your-secret-key-here'`, decorators in route files, `services/api.js` | Section 10 says `STAFF_JWT_SECRET_KEY` / `CUSTOMER_JWT_SECRET_KEY` |
| 8 business logic | OCR "currently NOT triggered", OTP "no notification system", FEFO "called by sales_routes.py" | Section 9 says these are fixed; logic moved to services |
| 2 DB | default `postgres:1234` | secrets should live only in `.env` |

An AI agent reading this file will follow the **wrong** half. This is the highest-priority fix because every future Antigravity session reads it.

### 1.2 Claims that look overstated or unproven

1. **"100% passing Pytest test coverage across services"**: ambiguous (100% pass? 100% coverage?). Coverage cannot be 100% with a single `test_services.py`; `pytest-cov` is not even in the stack table. Measure it.
2. **"Payment Gateway Integration" marked resolved** while the same text says "*simulated* signature verification". A simulated verifier that marks orders paid is a vulnerability, not a feature.
3. **"Cryptographically generated OTP displayed in customer portal"**: fine as a fallback, but the delivery OTP now exists in two places (DB + customer UI); confirm `regenerate-otp` and `Delivered` checks are staff-only and rate-limited.
4. **"All legacy limitations resolved"**: the list omits email notification, Tesseract/OCR failure behaviour, dead-code removal, production secrets, and every security concern below.

### 1.3 Original plan items that are not visibly done

| Planned | Evidence in new CLAUDE.md | Verdict |
|---|---|---|
| Delete `api.js` / `customerApi.js` | still listed as "legacy compatibility wrapper" | **Not done** |
| `shop`, `cart`, `admin`, `report`, `staffOrder` frontend services | not listed (only 15 services; no shop/cart/admin/report) | Likely components still call axios directly |
| `ErrorBoundary` | not listed in common/ | Probably missing |
| `auth/` package, `constants.py`, `utils/`, `logging_config.py` | not in directory tree | Probably missing or differently placed |
| `notification_service` (email/OTP delivery) | absent; `payment_service`, `audit_service` appear instead | **Not done** |
| `ocr_service` (thread wrapper) | absent from services | Verify where OCR is triggered |
| Remove legacy chatbot route + `ChatWidget` | Section 5 still lists `/api/chat/old`; tree shows only V2 | Docs inconsistent; verify |
| Only 3 TanStack hooks | `useMedicinesQuery`, `useOrdersQuery`, `useInventoryQuery` | Many pages likely still use `useEffect + useState` |
| `python-dotenv`, `pytesseract`, `opencv`, `Pillow`, `joblib`, `pytest-cov` in requirements | not in stack table | Verify `requirements.txt` |

### 1.4 New risks nobody has looked at (security and integrity)

1. **Prescription files are "served at `/uploads/prescriptions/<filename>`"**: if that is a public static path, anyone with (or guessing) a filename can read medical documents. Must be authenticated and authorised.
2. `POST /api/auth/register` ("Create staff user") must not be callable by the public or by non-admins.
3. Customer `forgot-password` / `reset-password` with no email system: verify the reset token is **not returned in the API response**.
4. No evidence of login rate-limiting, upload validation (type/size/magic bytes), or server-side Rx enforcement.
5. Money/stock correctness under concurrency (double click on place order, double payment verify).
6. Migration safety: the Sale to SaleItem change touched live data; the backfill has to be proven.

---

## 2. Phase plan overview

| Phase | Name | Output | Blocking? |
|---|---|---|---|
| 1 | Truth reconciliation | Corrected `CLAUDE.md` | Yes, do first |
| 2 | Evidence run (verify every claim) | `VERIFICATION_REPORT.md` with real outputs | Yes |
| 3 | Finish the unfinished refactor | Legacy wrappers gone, services/hooks complete | After 2 |
| 4 | Security hardening | Fixes for 1.4 | **Before any real deployment** |
| 5 | Data integrity and concurrency | Tests + reconciliation | After 4 |
| 6 | Test depth and CI | Coverage number, GitHub Actions | After 5 |
| 7 | Release checklist | Docs, rollback, handover | Last |

---

## Phase 1: Truth reconciliation (docs only, no code changes)

Goal: `CLAUDE.md` describes the code **as it is**. Do this by generating facts from the code, not from memory.

### 1.1 Generate ground truth

```bash
# Routes actually registered
cd backend
python - <<'PY'
from app import create_app
app = create_app()
for r in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
    if r.rule.startswith("/api"):
        print(f"{','.join(sorted(r.methods - {'HEAD','OPTIONS'})):<12} {r.rule}")
PY > ../docs_generated_routes.txt

# Tables/columns actually in the migrated DB
psql "$DATABASE_URL" -c "\dt"
psql "$DATABASE_URL" -c "\d sales" -c "\d sale_items" -c "\d purchases" -c "\d suppliers" \
  -c "\d orders" -c "\d medicine_batches" -c "\d sale_batch_allocations" -c "\d prescription_pages"

# Frontend routes
grep -n "<Route" frontend/src/App.js > docs_generated_frontend_routes.txt

# Env vars actually read
grep -rhoE "os\.getenv\(['\"][A-Z_]+|environ\[['\"][A-Z_]+|process\.env\.[A-Z_]+" backend frontend/src | sort -u
```

### 1.2 Rewrite these CLAUDE.md sections (only from the generated files)

- **Section 4**: replace with the real `\d` output, covering `suppliers`, `sale_items`, `prescription_pages`, payment-related columns, `medicine_batches.cost_price` and the allocation tables' real FKs. Mark any column that is deprecated (e.g. old `sales.medicine_id`).
- **Section 5**: replace with `docs_generated_routes.txt` grouped by blueprint. Add a permission column (`public` / `staff` / `Admin` / `customer`), read from the decorators.
- **Section 6**: replace with the generated frontend routes; remove "single item POS", "backend 404", "shows LIST".
- **Section 7**: rewrite to the real secrets (`STAFF_JWT_SECRET_KEY`, `CUSTOMER_JWT_SECRET_KEY`), where the decorators live now, and the real HTTP client file.
- **Section 8**: rewrite Prescription workflow, OTP and FEFO to the real call chain (`route → service → InventoryService`). Remove "currently NOT triggered".
- **Section 2 Database**: remove the `postgres:1234` default string; write "see `.env.example`".
- **Section 9**: rename to "Resolved items", and add a column **Evidence** (file + test name) per item. Items without evidence move to a new **"Open items"** section (Phase 2 decides).
- Add **Section 13 "Open items and known limitations"** (initially from Phase 2 results).

### 1.3 Acceptance for Phase 1

```bash
# No stale phrases remain
grep -nE "No SaleItem|NO FK|does NOT create batch|backend 404|shows LIST|currently NOT triggered|your-secret-key-here|single item" CLAUDE.md
# expected: no output
```

Commit: `docs: reconcile CLAUDE.md with actual code`.

---

## Phase 2: Evidence run: prove every claim

Create `scripts/verify_all.sh` and run it. Antigravity must paste the full output into `VERIFICATION_REPORT.md`.

```bash
#!/usr/bin/env bash
set -u
echo "== 1. Fresh DB from migrations =="
dropdb --if-exists msms_verify && createdb msms_verify
export DATABASE_URL=postgresql://postgres:***@localhost/msms_verify
cd backend && flask db upgrade && python init_db.py && python seed_pharmacy_catalog.py && echo OK-FRESH

echo "== 2. Migration downgrade/upgrade round trip =="
flask db downgrade -1 && flask db upgrade && echo OK-ROUNDTRIP

echo "== 3. Tests + coverage =="
python -m pytest tests/ -q --cov=services --cov=routes --cov-report=term-missing

echo "== 4. Lint + dead code =="
python -m ruff check . ; vulture . --min-confidence 80 --exclude migrations,venv,tests

echo "== 5. Frontend =="
cd ../frontend && npm ci && npm test -- --watchAll=false && npm run build
npx knip || true

echo "== 6. Forbidden patterns =="
cd ..
echo "-- axios/localStorage inside components:"; grep -rnE "axios|localStorage" frontend/src/components || echo none
echo "-- hardcoded localhost:"; grep -rn "localhost:5000" frontend/src backend --include=*.js --include=*.jsx --include=*.py | grep -v test || echo none
echo "-- raw error leak:"; grep -rnE "str\(e\)|str\(exc\)" backend/routes backend/services || echo none
echo "-- bare except:"; grep -rnE "except\s*:|except Exception" backend/routes || echo none
echo "-- print/console.log:"; grep -rnE "^\s*print\(|console\.log" backend frontend/src | grep -v tests || echo none
echo "-- direct SQLAlchemy in routes:"; grep -rnE "\.query\.|db\.session" backend/routes || echo none
```

### Claim-by-claim proof table (fill the "Evidence" column)

| # | Claim | Proof required | Pass criteria |
|---|---|---|---|
| 1 | Multi-item POS atomic | pytest: 3-item sale; 2nd item insufficient stock | 0 `Sale`, 0 `SaleItem`, stock unchanged after failure |
| 2 | FEFO order | pytest: batches exp D1<D2<D3, sell across them | allocations consume D1 fully first; expired batch never used |
| 3 | Receive creates batch | pytest: Pending→Received | 1 batch, `medicine.quantity` +N; second receive returns 409 |
| 4 | Async OCR runs | place Rx order in test with OCR mocked | `prescription_ocr_results` row exists; failure produces `FAILED` status, not an exception |
| 5 | Multi-page Rx | upload 2 files | 2 `prescription_pages` rows, viewer shows both |
| 6 | Replenishment order | POST suggestions | Pending `purchases` rows with valid `supplier_id` FK |
| 7 | Supplier CRUD | route tests incl. permission | non-admin gets 403 |
| 8 | Dead stock | GET endpoint with seeded data | JSON matches analyzer, 200 not 404 |
| 9 | OTP | transition tests | wrong OTP rejected; OTP only visible to the owning customer |
| 10 | Payment | see Phase 4.4 | server never trusts client "paid" |
| 11 | Chatbot KB seed + persistence | restart app, query | KB count > 0 after `init_db.py`; retrained model file present after restart |
| 12 | Invoice PDF | generate for 3-item sale | PDF opens, has items, totals, batch no |
| 13 | Old data migrated | run migration on a **copy of a pre-refactor dump** | `count(sales WHERE medicine_id IS NOT NULL)` == `count(sale_items)` for backfilled rows; totals unchanged: `SUM(sales.total)` before == after |

Report format (`VERIFICATION_REPORT.md`): one row per item: PASS / FAIL / NOT-VERIFIABLE with pasted output. FAIL and NOT-VERIFIABLE items become **Open items** and go to Phase 3–5.

Item 13 is the most important one and the most likely to have been skipped. Do it using the backup you took before Phase 4 of round 1 (`backup_before_refactor.sql`).

---

## Phase 3: Finish the unfinished refactor

Do only what Phase 2 shows as incomplete. Likely list:

### 3.1 Remove legacy frontend wrappers

```bash
grep -rn "services/api'\|services/customerApi'\|from './api'\|from './customerApi'" frontend/src
```
For every hit: swap to the domain service. When the grep is empty, delete `api.js` and `customerApi.js`.

### 3.2 Missing frontend services (create if components call axios/httpClient directly)

`shop.service.js`, `cart.service.js`, `admin.service.js`, `report.service.js`, `staffOrder.service.js` (if `order.service.js` mixes staff and customer, split it: `staffOrder.service.js` and `customerOrder.service.js`; two audiences, two token stores, avoid mixing).

Find offenders:
```bash
grep -rnE "httpClient|axios|apiClient\." frontend/src/components frontend/src/pages 2>/dev/null
```
Rule: **components import hooks, hooks import services, services import httpClient.** Nothing else.

### 3.3 Server state through TanStack Query, everywhere

Find components still using manual fetching:
```bash
grep -rln "useEffect" frontend/src/components | xargs grep -ln "service\.\|\.get(\|\.post("
```
Convert each to a `use<Thing>Query` / `use<Thing>Mutation` hook (centralise query keys in `frontend/src/hooks/queryKeys.js`):

```js
// frontend/src/hooks/queryKeys.js
export const QK = Object.freeze({
  medicines: (f) => ['medicines', f],
  orders: (f) => ['staff-orders', f],
  order: (id) => ['order', id],
  customerOrders: ['customer-orders'],
  cart: ['customer-cart'],
  suppliers: ['suppliers'],
  expiry: ['expiry-alerts'],
  deadStock: (d) => ['dead-stock', d],
  replenishment: ['replenishment'],
});
```
Mutations must call `queryClient.invalidateQueries({ queryKey: ... })` and show errors through `useAlert`.

### 3.4 Error boundary and 404 route

```jsx
// frontend/src/components/common/ErrorBoundary.jsx
import React from 'react';

export default class ErrorBoundary extends React.Component {
  state = { hasError: false };
  static getDerivedStateFromError() { return { hasError: true }; }
  componentDidCatch(error, info) { console.error('UI crash', error, info.componentStack); }
  render() {
    if (!this.state.hasError) return this.props.children;
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-4">
        <h1 className="text-xl font-semibold">Something went wrong</h1>
        <button className="px-4 py-2 rounded bg-blue-600 text-white" onClick={() => window.location.assign('/')}>
          Go home
        </button>
      </div>
    );
  }
}
```
Wrap `<App />` in `index.js`, and add `<Route path="*" element={<NotFound />} />`.

### 3.5 Backend structure items (verify location, create if missing)

| Item | Check | Action if missing |
|---|---|---|
| Shared JWT helpers | `grep -rn "jwt.decode\|jwt.encode" backend` → must appear in **one** module | consolidate into `backend/auth/jwt_utils.py` |
| Decorators | `grep -rn "def token_required\|def customer_token_required" backend` → exactly 1 each | consolidate |
| Constants | `grep -rnE "'Pending Review'\|\"Out for Delivery\"\|'Received'" backend/routes backend/services` | move to `constants.py` |
| Logging | `grep -rn "logging" backend/app.py` | add `logging_config.py` with rotating file handler |
| Thin routes | the "direct SQLAlchemy in routes" grep above must be empty | move queries to services |
| OCR launch | `grep -rn "Thread(" backend` → exactly one wrapper | `services/ocr_service.start_ocr_async` |
| Notifications | no module | add `notification_service.py` (see round 1 plan §6.1): console in dev, SMTP when configured; failures are logged, never raised |

### 3.6 Requirements audit

```bash
pip install pipdeptree && pipdeptree -r -p pytesseract,opencv-python-headless,Pillow,joblib,python-dotenv,pytest-cov
python - <<'PY'
import re,subprocess,sys
imports=subprocess.check_output("grep -rhoE '^(import|from) [a-zA-Z0-9_]+' backend --include=*.py",shell=True,text=True)
print(sorted(set(re.findall(r'(?:import|from) (\w+)',imports))))
PY
```
Every third-party import must be pinned in `requirements.txt`. Add `pytest-cov`. Test: create a fresh venv, `pip install -r requirements.txt`, run the app.

### 3.7 Dead code removal (evidence-based)

Run `vulture` + `knip` + the `grep` rule (#4). Remove only confirmed-unused items, commit separately: `chore: remove dead code (<list>)`. Specifically confirm and remove or justify: legacy chatbot route/`ChatWidget`, `create_ocr_tables.py`, `migrate_batches.py`, `CODE_DETAILS.md`, deprecated `Sale` columns (keep until Phase 5 sign-off).

---

## Phase 4: Security hardening (do before any real use)

### 4.1 Prescription files must be private

```bash
grep -rn "uploads/prescriptions\|send_from_directory\|static_folder" backend
```
If prescriptions are reachable by URL without a token, fix:

```python
# backend/routes/prescription_routes.py   (register in app.py)
import os
from flask import Blueprint, current_app, send_from_directory, request
from auth.decorators import token_required   # staff
from errors import NotFoundError, PermissionDeniedError, AuthenticationError
from auth.jwt_utils import bearer_token_from_request, decode_token
from models.order import Order
from models.prescription_ocr import PrescriptionPage

prescription_bp = Blueprint("prescriptions", __name__, url_prefix="/api/prescriptions")


def _resolve_actor():
    """Return ('staff', claims) or ('customer', claims); raise if neither token is valid."""
    token = bearer_token_from_request()
    for kind, key in (("staff", "STAFF_JWT_SECRET_KEY"), ("customer", "CUSTOMER_JWT_SECRET_KEY")):
        try:
            return kind, decode_token(token, key)
        except AuthenticationError:
            continue
    raise AuthenticationError("Invalid token")


@prescription_bp.route("/<int:order_id>/pages/<int:page_id>", methods=["GET"])
def get_page(order_id, page_id):
    kind, claims = _resolve_actor()
    order = Order.query.get(order_id)
    page = PrescriptionPage.query.filter_by(id=page_id, order_id=order_id).first()  # VERIFY column names
    if not order or not page:
        raise NotFoundError("Not found")
    if kind == "customer" and claims.get("customer_id") != order.customer_id:
        raise PermissionDeniedError("Not your prescription")
    root = os.path.join(current_app.config["UPLOAD_ROOT"], "prescriptions")
    return send_from_directory(root, os.path.basename(page.file_path), as_attachment=False)
```
Then: remove prescriptions from any public static route, set `Cache-Control: private, no-store`, and update `PrescriptionViewerModal.jsx` to fetch images via the authenticated client as blobs (`responseType: 'blob'` then `URL.createObjectURL`), because `<img src>` cannot send a Bearer header.

Test: unauthenticated request → 401; customer B requesting customer A's file → 403; staff → 200.

### 4.2 Upload validation (prescriptions and medicine images)

```python
# backend/utils/files.py
import imghdr, os, uuid
from werkzeug.utils import secure_filename
from errors import ValidationError

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".pdf"}
MAX_FILES_PER_ORDER = 5


def _sniff(stream) -> str | None:
    head = stream.read(8); stream.seek(0)
    if head.startswith(b"%PDF"):
        return "pdf"
    return imghdr.what(None, head)   # 'jpeg' | 'png' | None  (imghdr is removed in Python 3.13; use Pillow's Image.open().format if on 3.13+)


def save_upload(file_storage, dest_dir: str) -> str:
    ext = os.path.splitext(secure_filename(file_storage.filename or ""))[1].lower()
    if ext not in ALLOWED_EXT:
        raise ValidationError("Unsupported file type", details={"allowed": sorted(ALLOWED_EXT)})
    kind = _sniff(file_storage.stream)
    if kind not in {"pdf", "jpeg", "png"}:
        raise ValidationError("File content does not match its extension")
    os.makedirs(dest_dir, exist_ok=True)
    name = f"{uuid.uuid4().hex}{ext}"           # never trust or reuse the client filename
    file_storage.save(os.path.join(dest_dir, name))
    return name
```
Enforce `MAX_CONTENT_LENGTH` (already in config), cap files per order, and add tests for a `.php` renamed to `.jpg`, an oversized file and a path-traversal name.

### 4.3 Auth hardening

| Check | Command | Required result |
|---|---|---|
| Staff register protected | `grep -n "register" -B3 backend/routes/auth_routes.py` | `@token_required` + Admin only |
| JWT algorithm pinned | `grep -rn "jwt.decode" backend` | `algorithms=["HS256"]` always |
| Token type confusion | test: staff token on a customer route and vice versa | 401 both ways |
| Password reset | read `forgot-password` implementation | token **never in HTTP response** (only in email/log in dev), single-use, expires ≤ 30 min |
| Brute force | none expected | add rate limit (below) |
| Password policy | register/change-password | min length 8–10, validated server side |
| Customer inactive | login & token routes | `is_active=False` rejected |

Rate limiting:
```bash
pip install Flask-Limiter
```
```python
# backend/extensions.py
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
limiter = Limiter(key_func=get_remote_address, default_limits=["300 per minute"])
# app factory: limiter.init_app(app)
# on login routes: @limiter.limit("5 per minute")
```

### 4.4 Payments: no simulated verification in production

Rules:
1. `orders.payment_status` is changed **only server-side** by `PaymentService.verify` (never from a client-sent flag).
2. Simulated provider is selectable only when `PAYMENT_PROVIDER=simulated` **and** `FLASK_ENV != production`; boot must fail otherwise.
3. COD orders: `payment_status='PENDING_COD'`, set to `PAID` only when delivery is confirmed by OTP.
4. Idempotency: `verify` called twice with the same payment id returns the same result and does not double-apply.

```python
# config.py (add)
PAYMENT_PROVIDER = os.getenv("PAYMENT_PROVIDER", "cod")      # cod | simulated | razorpay
# ProductionConfig.__init__-style guard:
if os.getenv("FLASK_ENV") == "production" and os.getenv("PAYMENT_PROVIDER") == "simulated":
    raise RuntimeError("Simulated payments are not allowed in production")
```
Real gateway (Razorpay etc.) is a separate task: you must supply credentials and decide on webhooks. Do not let Antigravity invent keys.

### 4.5 Server-side business rules

Test each through the API, not the UI:
- Rx medicine in an online order without prescription → 400.
- POS sale of Rx medicine: confirm intended policy (allowed for staff? needs prescription reference?). Decide and document.
- Quantity ≤ 0, quantity > stock, nonexistent medicine, expired-only stock → proper 4xx, never 500.
- Customer cannot read/cancel another customer's order (`GET/POST /api/customer/orders/<id>`) → 404/403.
- Customer cannot cancel after `Out for Delivery`.
- `Cancel` restores stock to the **same batches** it was taken from (via `order_batch_allocations`). Verify this exists; if not, implement and test.
- Staff-only endpoints reject customer tokens; Admin-only endpoints reject Manager/Staff.

### 4.6 Misc

- CORS: origins from env only; no `*`.
- Production: `DEBUG=False`, no Flask dev server (use `gunicorn -w 4 app:create_app()`; note async OCR threads work per-worker, which is acceptable at this scale).
- Error responses: no stack traces/SQL text. Test by forcing a DB error.
- Dependency audit: `pip-audit` and `npm audit --omit=dev`; record results, upgrade criticals.
- Log hygiene: never log passwords, JWTs, OTPs, or prescription text.

---

## Phase 5: Data integrity and concurrency

### 5.1 Stock reconciliation invariant (must hold at all times)

```sql
-- medicines.quantity must equal the sum of ACTIVE batch quantities
SELECT m.medicine_id, m.name, m.quantity AS cached, COALESCE(SUM(b.quantity),0) AS batches
FROM medicines m
LEFT JOIN medicine_batches b ON b.medicine_id = m.medicine_id AND b.status = 'ACTIVE'
GROUP BY m.medicine_id HAVING m.quantity <> COALESCE(SUM(b.quantity),0);
```
Run after: seed, each test scenario, the old-data migration, and a 100-sale random simulation (script `scripts/simulate_load.py`). Expected: zero rows. Any rows → fix before moving on. The existing `/api/inventory/expiry/reconciliation` endpoint should use the same query.

### 5.2 Concurrency tests (PostgreSQL, not SQLite)

```python
# backend/tests/test_concurrency.py
import threading
from services.sales_service import SalesService

def test_two_cashiers_cannot_oversell(app_ctx_factory, medicine_with_stock):
    """stock = 5; two threads each sell 4. Exactly one must succeed."""
    results = []
    def worker():
        with app_ctx_factory():
            try:
                SalesService.create_sale(cashier_id=1, customer_name="x",
                    items=[{"medicine_id": medicine_with_stock, "quantity": 4}])
                results.append("ok")
            except Exception as e:
                results.append(type(e).__name__)
    ts = [threading.Thread(target=worker) for _ in range(2)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert results.count("ok") == 1
    assert "InsufficientStockError" in results
```
Add the same for: two online orders for the last unit, receive-purchase called twice simultaneously (only one batch), double click on "place order" (idempotency key or unique constraint per cart snapshot).

### 5.3 Transaction rules (review every service)

- A service commits **once**, at the end; helpers never commit.
- Any exception → rollback (global handler already does this).
- Notifications and OCR start **after** commit, and their failure never fails the order.

### 5.4 Migration hygiene

```bash
flask db heads                 # exactly 1 head
flask db check                 # no pending model changes not captured in a migration
```
Every migration reviewed for: `downgrade()` implemented, backfill SQL idempotent, no `DROP` of data in this release. Keep deprecated `sales.medicine_id/quantity/price` for one release; schedule the "contract" migration only after Phase 2 item 13 passes and the app has run on real data for a cycle.

---

## Phase 6: Test depth and CI

### 6.1 Measure, don't claim
```bash
pip install pytest-cov
python -m pytest tests/ --cov=services --cov=routes --cov=auth --cov-report=term-missing --cov-fail-under=70
```
Target: services ≥ 85%, overall ≥ 70%, and replace the "100%" phrase in CLAUDE.md with the measured number.

### 6.2 Minimum backend test files (split the single `test_services.py`)

```
tests/
  conftest.py                     # PostgreSQL test DB fixtures, factories
  test_auth.py                    # staff/customer isolation, roles, inactive, rate limit
  test_sales_service.py
  test_inventory_fefo.py
  test_purchase_service.py
  test_order_service.py           # transitions table, OTP, cancel restocks
  test_prescription_access.py     # 4.1
  test_uploads.py                 # 4.2
  test_payment_service.py         # 4.4, idempotency
  test_replenishment_service.py
  test_dead_stock.py
  test_concurrency.py             # 5.2
  test_migrations.py              # upgrade/downgrade on empty DB
```

### 6.3 Frontend tests
Cover: `ProtectedRoute` (staff, customer, role), auth stores (login/logout/storage), `httpClient` 401 handling, `usePosCart` totals, `StatusBadge`, Checkout validation (Rx requires file), one `useQuery` hook with a mocked service.

### 6.4 CI (GitHub Actions)

```yaml
# .github/workflows/ci.yml
name: ci
on: [push, pull_request]
jobs:
  backend:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env: { POSTGRES_PASSWORD: postgres, POSTGRES_DB: msms_test }
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U postgres" --health-interval 5s --health-timeout 5s --health-retries 10
    env:
      FLASK_ENV: testing
      TEST_DATABASE_URL: postgresql://postgres:postgres@localhost/msms_test
      DATABASE_URL: postgresql://postgres:postgres@localhost/msms_test
      SECRET_KEY: ci
      STAFF_JWT_SECRET_KEY: ci-staff
      CUSTOMER_JWT_SECRET_KEY: ci-customer
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11", cache: pip }
      - run: sudo apt-get update && sudo apt-get install -y tesseract-ocr
      - run: pip install -r backend/requirements.txt
      - run: cd backend && ruff check . && flask db upgrade && python -m pytest tests -q --cov=services --cov-fail-under=70
  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: npm, cache-dependency-path: frontend/package-lock.json }
      - run: cd frontend && npm ci && npm test -- --watchAll=false && npm run build
        env: { CI: "true", REACT_APP_API_BASE_URL: "http://localhost:5000/api", REACT_APP_UPLOADS_BASE_URL: "http://localhost:5000/uploads" }
```
Adjust Python version to the one you run locally (spaCy 3.7 and the pinned pandas need ≤3.11/3.12).

---

## Phase 7: Release checklist and handover

- [ ] `VERIFICATION_REPORT.md` has zero FAIL rows (or each FAIL is an accepted item in CLAUDE.md §13 with an owner)
- [ ] Fresh install from README works on a clean machine/VM using only documented steps
- [ ] Upgrade from the pre-refactor dump works; row counts and revenue totals match
- [ ] `backup`/`restore` and `flask db downgrade` procedure written in README
- [ ] `.env.example` lists every variable the app reads (compare with the grep from Phase 1.1)
- [ ] Production secrets generated, `.env` not in git (`git log --all -- backend/.env` is empty; if a secret was ever committed, rotate it)
- [ ] `CLAUDE.md` updated last; contains measured coverage, real routes, real schema, open items
- [ ] Demo script: POS 3-item sale → invoice; online Rx order → OCR → staff approve → out for delivery → OTP delivered; purchase receive → batch visible in expiry dashboard; replenishment → purchase order

---

## Definition of done (strict)

1. `scripts/verify_all.sh` exits 0 and the output is archived in `VERIFICATION_REPORT.md`.
2. CLAUDE.md contains none of the stale phrases (Phase 1.3 grep is empty).
3. No axios/localStorage in components, no direct DB access in routes, no duplicated decorators/JWT code, no legacy API wrappers.
4. Prescription files are unreachable without authorisation (test proves it).
5. No simulated payment path is reachable in production config.
6. Stock invariant query returns zero rows after the load simulation and old-data migration.
7. Coverage is measured and ≥ target; CI is green on a clean clone.
