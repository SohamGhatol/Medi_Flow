# CLAUDE.md  Medi-Flow Systems: Complete AI Context File

> **READ THIS ENTIRE FILE BEFORE MAKING ANY CHANGES.**
> This file is the ground truth for the Medi-Flow codebase. It documents the actual implementation
> (not the aspirational docs), known gaps, exact model fields, route URLs, and design decisions.
> Do NOT rely on `CODE_DETAILS.md` alone  it is partially out of date.

---

## 1. PROJECT OVERVIEW

**Medi-Flow Systems** is a full-stack pharmacy management system with two distinct portals:

1. **Staff/Admin Portal**  Inventory management, POS billing, procurement, reporting, analytics, and online order processing.
2. **Customer E-Commerce Portal**  Online medicine shop, shopping cart, checkout with prescription upload, and order tracking.

Both portals share a **single React SPA** frontend and a **single Flask REST API** backend.

---

### 2. TECHNOLOGY STACK (EXACT VERSIONS)

### Backend (`backend/`)
| Package | Version | Purpose |
|---|---|---|
| Flask | 2.3.2 | Web framework |
| Flask-SQLAlchemy | 3.0.5 | ORM |
| Flask-Migrate | 4.0.5 | Database migrations (Alembic) |
| psycopg2-binary | 2.9.7 | PostgreSQL driver |
| bcrypt | 4.0.1 | Staff password hashing |
| PyJWT | 2.8.0 | JWT tokens (segregated secrets for Staff & Customer) |
| Flask-CORS | 4.0.0 | CORS for localhost:3000 |
| reportlab | 4.0.4 | PDF invoice generation |
| pandas | 2.0.3 | Data analytics |
| spacy | 3.7.2 | NLP entity extraction |
| scikit-learn | 1.3.2 | Intent classification |
| fuzzywuzzy | 0.18.0 | Fuzzy drug name matching |
| python-Levenshtein | 0.23.0 | fuzzywuzzy speedup |
| nltk | 3.8.1 | NLP support |
| pytest | 9.0.3 | Backend unit & integration test runner |
| ruff | 0.17.0 | High-performance Python linter & code formatter |

### Frontend (`frontend/`)
- React 18.2 + React Router DOM v6
- Tailwind CSS 3.3.2 (PostCSS + Autoprefixer)
- Axios 1.4 (configured with unified httpClient & interceptors)
- Chart.js 4.3 + react-chartjs-2 5.3
- @tanstack/react-query 5.104 (query caching & server synchronization)
- zustand 5.0 (lightweight client state management: auth, cart)
- @testing-library/react 14 & @testing-library/jest-dom 5 (Jest unit testing)

### Database
- PostgreSQL — default DB name: `msms_db`
- Default connection: `postgresql://postgres:1234@localhost/msms_db`
- Configurable via `DATABASE_URL` env var

---

## 3. DIRECTORY STRUCTURE (ACTUAL)

```
MEdi FLow/
+-- backend/
   +-- app.py                    # Flask application factory (registers blueprints, error handlers)
   +-- config.py                 # Configuration (SECRET_KEY, JWT keys, DB URI, upload paths)
   +-- errors.py                 # Unified error taxonomy (AppError, ValidationError, NotFoundError, etc.)
   +-- init_db.py                # Seeds Roles, default Admin user, and Chatbot KB
   +-- seed_pharmacy_catalog.py  # Seeds comprehensive medicine catalog with multi-batch stock
   +-- create_database.py        # Database creation helper
   +-- ocr_engine.py             # OCR processing engine (pytesseract + OpenCV)
   +-- pyproject.toml            # Ruff linter and Pytest configuration
   
   +-- models/
      +-- __init__.py            # db = SQLAlchemy(); registers ALL models
      +-- user.py                # Role, User (bcrypt passwords)
      +-- medicine.py            # Company, Medicine
      +-- supplier.py            # Supplier (lead time, contact, address)
      +-- sale.py                # Sale, SaleItem (multi-item sales with line items)
      +-- purchase.py            # Purchase (supplier_id FK -> suppliers.supplier_id)
      +-- customer.py            # Customer (werkzeug passwords), CartItem
      +-- order.py               # Order, OrderItem, OrderStatusHistory
      +-- batch.py               # MedicineBatch, SaleBatchAllocation, OrderBatchAllocation
      +-- chatbot_kb.py          # ChatbotKB (JSONB), ChatbotLog
      +-- prescription_ocr.py   # PrescriptionOCRResult, PrescriptionMedicineExtraction, PrescriptionPage
   
   +-- services/
      +-- auth_service.py        # Staff authentication & JWT issuing
      +-- customer_auth_service.py # Customer authentication, registration & JWT
      +-- medicine_service.py    # Medicine catalog CRUD, search, and stock tracking
      +-- sales_service.py       # POS multi-item sales transactions with FEFO allocation
      +-- purchase_service.py    # Procurement lifecycle, receipt & automatic batch creation
      +-- order_service.py       # Customer orders, status transitions, OTP verification, Rx approval
      +-- inventory_service.py   # FEFO batch allocation, stock synchronization
      +-- replenishment_service.py # Smart stock replenishment calculation & purchase order creation
      +-- report_service.py      # Sales analytics, PDF invoices, and CSV data exports
      +-- supplier_service.py    # Supplier directory management
      +-- payment_service.py     # Payment gateway intent creation & transaction verification
      +-- audit_service.py       # System auditing & activity logging
      +-- dead_stock_service.py  # Slow-moving & dead inventory analytics
   
   +-- routes/
      +-- auth_routes.py         # /api/auth — staff auth endpoints
      +-- medicine_routes.py     # /api/medicines — catalog management
      +-- sales_routes.py        # /api/sales — POS multi-item sales & history
      +-- purchase_routes.py     # /api/purchase — procurement & receipt
      +-- report_routes.py       # /api/reports — reporting & PDF invoices
      +-- admin_routes.py        # /api/admin — user management & audit logs
      +-- staff_order_routes.py  # /api/staff — online order processing, Rx review, OTP
      +-- demand_routes.py       # /api/demand — sales trends & heatmap
      +-- replenishment_routes.py # /api/inventory/replenishment — suggestions & PO generation
      +-- expiry_routes.py       # /api/inventory/expiry — batch expiry tracking & actions
      +-- dead_stock_routes.py   # /api/inventory/dead-stock — dead inventory analytics
      +-- supplier_routes.py     # /api/suppliers — supplier directory
      +-- payment_routes.py      # /api/payments — payment intents & verification
      +-- customer_auth_routes.py # /api/customer — customer auth & profile
      +-- customer_product_routes.py # /api/shop — online store catalog
      +-- customer_cart_routes.py # /api/customer/cart — customer shopping cart
      +-- customer_order_routes.py # /api/customer/orders — order placement & tracking
      +-- chatbot_routes_v2.py   # /api/chat — medical assistant chatbot
      +-- chatbot_training_routes.py # /api/chat/training — feedback & retraining
   
   +-- chatbot/
      +-- nlp_engine.py          # spaCy entity extraction + FuzzyWuzzy drug matching
      +-- chatbot_tools.py       # DB queries for medicine indications, dosage, warnings
      +-- chatbot_engine_v2.py   # Intent classification and response generator
      +-- training_system.py     # Feedback learning and intent updates
      +-- loader.py              # Knowledge base populator
   
   +-- migrations/               # Alembic / Flask-Migrate database migration scripts
   +-- tests/
      +-- test_services.py       # Pytest backend unit & integration tests

+-- frontend/src/
   +-- App.js                    # Route configuration with React Router v6 & React.lazy
   +-- index.css                 # Tailwind utility classes & design system tokens
   +-- config/
      +-- env.js                 # Environment configuration (API base URLs, timeouts, features)
   +-- context/
      +-- AuthContext.js         # Staff auth context (backward-compatible adapter)
      +-- AlertContext.js        # Global toast and dialog notifications
   +-- stores/
      +-- useAuthStore.js        # Zustand store for staff authentication state
      +-- useCustomerAuthStore.js # Zustand store for customer authentication state
      +-- usePosCartStore.js     # Zustand store for multi-item POS sales cart
      +-- useCustomerCartStore.js # Zustand store for customer online shopping cart
   +-- services/
      +-- httpClient.js          # Centralized Axios client with token injection & error normalizer
      +-- api.js                 # Legacy staff API client compatibility wrapper
      +-- customerApi.js         # Legacy customer API client compatibility wrapper
      +-- auth.service.js        # Staff auth service methods
      +-- customerAuth.service.js # Customer auth service methods
      +-- medicine.service.js    # Medicine service methods
      +-- sales.service.js       # POS & sales service methods
      +-- purchase.service.js    # Purchase & supplier service methods
      +-- order.service.js       # Staff & customer order service methods
      +-- replenishment.service.js # Inventory replenishment service methods
      +-- expiry.service.js      # Expiry alerts service methods
      +-- demand.service.js      # Demand analytics service methods
      +-- deadStock.service.js   # Dead stock service methods
      +-- supplier.service.js    # Supplier service methods
      +-- payment.service.js     # Payment service methods
      +-- chat.service.js        # Medical assistant chat service methods
   +-- hooks/
      +-- useAuth.js             # Staff auth hook
      +-- useCustomerAuth.js     # Customer auth hook
      +-- usePosCart.js          # POS billing cart hook
      +-- useMedicinesQuery.js   # TanStack Query hook for medicines
      +-- useOrdersQuery.js      # TanStack Query hook for staff orders
      +-- useInventoryQuery.js   # TanStack Query hook for inventory analytics
   +-- components/
      +-- common/                # Shared reusable UI components
         +-- MedicineForm.jsx    # Shared form for Add/Edit medicine
         +-- StatusBadge.jsx     # Reusable color-coded order & audit status badge
         +-- DataTable.jsx       # Generic paginated & filterable data table
         +-- EmptyState.jsx      # Generic placeholder for zero-data states
         +-- LoadingSpinner.jsx  # Animated SVG spinner
         +-- LoadingState.jsx    # Suspense fallback skeleton
         +-- Pagination.jsx      # Reusable pagination control
         +-- StatsCard.jsx       # Metric card with icons & trends
         +-- FilterBar.jsx       # Search & filter input bar
         +-- ProtectedRoute.jsx  # Route guards for staff & customer roles
      +-- features/
         +-- pos/                # POS billing components
            +-- PosCart.jsx      # Active POS item list with quantity steppers
            +-- PosPaymentModal.jsx # Payment tender & change calculation modal
            +-- PosReceiptModal.jsx # Printable receipt dialog
         +-- orders/
            +-- PrescriptionViewerModal.jsx # Multi-page prescription review & zoom modal
      +-- (Staff Pages) Dashboard, MedicineTable, AddMedicine, EditMedicine, SalesForm,
                        SalesHistory, Reports, AdminPanel, OnlineOrders, ExpiryDashboard,
                        SmartReplenishment, DemandAnalytics, DeadStockAnalytics
      +-- (Customer Pages) DualLoginPage, CustomerLogin, CustomerRegister, ProductCatalog,
                           ProductDetails, ShoppingCart, Checkout, OrderConfirmation,
                           CustomerDashboard, OrderDetails, OrderTracking
      +-- (Chatbot) ChatWidgetV2
   +-- __tests__/
      +-- format.test.js         # Formatting utility unit tests
      +-- httpClient.test.js     # ApiError and HTTP client tests
      +-- usePosCart.test.js     # POS cart hook tests
      +-- StatusBadge.test.js    # StatusBadge component unit tests
   +-- setupTests.js             # Jest DOM matchers initialization
```

---

## 4. EXACT DATABASE SCHEMA

### `roles`
```
role_id   INTEGER PK
role_name VARCHAR(20)  -- 'Admin', 'Manager', 'Staff'
```

### `users`
```
user_id       INTEGER PK
username      VARCHAR(50) UNIQUE
password_hash TEXT           -- bcrypt hashed
role_id       INTEGER FK -> roles.role_id
created_at    DATETIME
```

### `companies`
```
company_id     INTEGER PK
name           VARCHAR(100)
contact        VARCHAR(50)
address        TEXT
lead_time_days INTEGER DEFAULT 5
```

### `medicines`
```
medicine_id  INTEGER PK
name         VARCHAR(100)
company_id   INTEGER FK -> companies.company_id
batch_no     VARCHAR(50)
mfg_date     DATE
exp_date     DATE
quantity     INTEGER        -- aggregate cache (sum of active batches)
min_stock    INTEGER DEFAULT 10
price        NUMERIC(10,2) -- SELLING price (no separate selling_price field)
product_type VARCHAR(10)   -- 'OTC' or 'Rx'
category     VARCHAR(50)   DEFAULT 'Uncategorized'
generic_name VARCHAR(100)
dosage_form  VARCHAR(50)
strength     VARCHAR(50)
description  TEXT
image_url    VARCHAR(255)
```

> IMPORTANT: Medicine.price IS the selling price. There is no selling_price column.

### `sales`
```
sale_id       INTEGER PK
medicine_id   INTEGER FK -> medicines.medicine_id
quantity      INTEGER
price         NUMERIC(10,2)  -- unit price at time of sale
total         NUMERIC(10,2)
customer_name VARCHAR(100)
date          DATETIME
```

> IMPORTANT: No SaleItem model. One Sale = one medicine. No cashier_id FK on Sale.

### `purchases`
```
purchase_id   INTEGER PK
supplier_id   INTEGER        -- plain int, NO FK (no Supplier table exists)
medicine_id   INTEGER FK -> medicines.medicine_id
quantity      INTEGER
cost_price    NUMERIC(10,2)
total         NUMERIC(10,2)
invoice_no    VARCHAR(50)
date          DATETIME
status        VARCHAR(50)   -- 'Pending', 'Received', 'Cancelled'
expected_date DATETIME
```

### `customers`
```
customer_id   INTEGER PK
name          VARCHAR(100)
email         VARCHAR(120) UNIQUE
phone         VARCHAR(20)
password_hash VARCHAR(255)  -- werkzeug hashed (NOT bcrypt)
address       TEXT
city          VARCHAR(100)
state         VARCHAR(100)
pincode       VARCHAR(10)
created_at    DATETIME
is_active     BOOLEAN DEFAULT TRUE
```

### `cart_items`
```
cart_item_id  INTEGER PK
customer_id   INTEGER FK -> customers.customer_id
medicine_id   INTEGER FK -> medicines.medicine_id
quantity      INTEGER DEFAULT 1
added_at      DATETIME
```

### `orders`
```
order_id              INTEGER PK
customer_id           INTEGER FK -> customers.customer_id
order_date            DATETIME
total_amount          NUMERIC(10,2)
status                VARCHAR(50) -- 'Pending Review','Approved','Processing','Out for Delivery','Delivered','Rejected','Cancelled'
payment_method        VARCHAR(50) DEFAULT 'Cash on Delivery'
shipping_address      TEXT
shipping_city         VARCHAR(100)
shipping_state        VARCHAR(100)
shipping_pincode      VARCHAR(10)
requires_prescription BOOLEAN DEFAULT FALSE
prescription_uploaded BOOLEAN DEFAULT FALSE
prescription_file_path VARCHAR(255)
prescription_status   VARCHAR(50)  -- 'Pending', 'Approved', 'Rejected'
staff_notes           TEXT
reviewed_by           INTEGER      -- user_id (no FK constraint)
reviewed_at           DATETIME
updated_at            DATETIME
delivery_otp          VARCHAR(4)
```

### `order_items`
```
order_item_id INTEGER PK
order_id      INTEGER FK -> orders.order_id
medicine_id   INTEGER FK -> medicines.medicine_id
quantity      INTEGER
unit_price    NUMERIC(10,2)
subtotal      NUMERIC(10,2)
product_type  VARCHAR(10)  -- snapshot 'OTC'/'Rx' at order time
```

### `order_status_history`
```
history_id  INTEGER PK
order_id    INTEGER FK -> orders.order_id
status      VARCHAR(50)
changed_by  INTEGER      -- user_id (no FK constraint)
changed_at  DATETIME
notes       TEXT
```

### `medicine_batches`
```
batch_id    INTEGER PK
medicine_id INTEGER FK -> medicines.medicine_id
batch_no    VARCHAR(100)
mfg_date    DATE
exp_date    DATE
quantity    INTEGER DEFAULT 0
status      VARCHAR(50)  -- 'ACTIVE', 'EXPIRED', 'DEPLETED', 'UNKNOWN_EXPIRY'
created_at  DATETIME
updated_at  DATETIME
```

### `sale_batch_allocations`
```
allocation_id INTEGER PK
sale_id       INTEGER FK -> sales.sale_id
batch_id      INTEGER FK -> medicine_batches.batch_id
quantity      INTEGER
created_at    DATETIME
```

### `order_batch_allocations`
```
allocation_id  INTEGER PK
order_item_id  INTEGER FK -> order_items.order_item_id
batch_id       INTEGER FK -> medicine_batches.batch_id
quantity       INTEGER
created_at     DATETIME
```

### `chatbot_kb`
```
id           INTEGER PK
drug_id      TEXT UNIQUE
name         TEXT
data         JSONB   -- dosage, indications, contraindications, side_effects, interactions
last_updated DATETIME
```

### `chatbot_logs`
```
id            INTEGER PK
user_id       INTEGER FK -> users.user_id (nullable)
query_text    TEXT
intent        TEXT
entities      JSONB
response_text TEXT
timestamp     DATETIME
flagged       BOOLEAN DEFAULT FALSE
```

### `prescription_ocr_results`
```
id                 INTEGER PK
order_id           INTEGER FK -> orders.order_id
raw_ocr_text       TEXT
processing_status  VARCHAR(50) -- 'PROCESSING', 'COMPLETED', 'FAILED', 'VERIFIED'
overall_confidence FLOAT
created_at         DATETIME
updated_at         DATETIME
```

### `prescription_medicine_extractions`
```
id                  INTEGER PK
ocr_result_id       INTEGER FK -> prescription_ocr_results.id
medicine_id         INTEGER FK -> medicines.medicine_id (nullable)
extracted_name      VARCHAR(255)
extracted_strength  VARCHAR(100)
extracted_dosage    VARCHAR(100)
extracted_duration  VARCHAR(100)
confidence_score    FLOAT
match_status        VARCHAR(50) -- 'HIGH', 'MEDIUM', 'LOW', 'NO_MATCH', 'AMBIGUOUS'
candidate_medicines JSON        -- array of alternatives when AMBIGUOUS
```

---

## 5. COMPLETE API ROUTES

### Staff Portal (require `Authorization: Bearer <staffJWT>`)

**Auth  /api/auth**
- POST /api/auth/login  Staff login, returns JWT
- POST /api/auth/register  Create staff user
- GET  /api/auth/profile  Current user profile

**Medicines  /api/medicines**
- GET    /api/medicines/       List with search/filter
- POST   /api/medicines/       Add new medicine
- GET    /api/medicines/<id>   Get by ID
- PUT    /api/medicines/<id>   Update
- DELETE /api/medicines/<id>   Delete

**Sales (POS)  /api/sales**
- GET  /api/sales/               List sales
- POST /api/sales/               Create sale (single item, FEFO)
- GET  /api/sales/<id>           Get sale
- GET  /api/sales/invoice/<id>   Generate PDF invoice

**Purchases  /api/purchase**
- GET /api/purchase/                List purchases
- POST /api/purchase/               Create purchase (Admin only); creates MedicineBatch if Received
- GET /api/purchase/<id>            Get purchase
- PUT /api/purchase/<id>/status     Update status (Pending->Received does NOT create batch)

**Reports  /api/reports**
- Multiple GET endpoints for analytics and PDF

**Admin  /api/admin**
- User management, audit logs (Admin role required)

**Staff Orders  /api/staff**
- GET  /api/staff/online-orders                               List all orders
- GET  /api/staff/online-orders/<id>                         Order detail + items + history
- GET  /api/staff/online-orders/<id>/prescription            Serve prescription file
- POST /api/staff/online-orders/<id>/review-prescription     Approve/reject Rx (Admin only)
- GET  /api/staff/online-orders/<id>/ocr                     Get OCR results
- POST /api/staff/online-orders/<id>/ocr/confirm             Mark OCR verified
- PUT  /api/staff/online-orders/<id>/status                  Update order status
- POST /api/staff/online-orders/<id>/add-note                Add staff note
- GET  /api/staff/online-orders/stats                        Order statistics
- POST /api/staff/online-orders/<id>/regenerate-otp          Regenerate delivery OTP

**Demand  /api/demand**
- GET /api/demand/heatmap    Day-of-week demand heatmap
- GET /api/demand/trend      Daily trend for one medicine (medicine_id required)
- GET /api/demand/ranking    Top 10 medicines by demand

**Replenishment  /api/inventory/replenishment**
- GET /api/inventory/replenishment  Predictions only (no POST to create orders)

**Expiry  /api/inventory/expiry**
- GET /api/inventory/expiry/alerts            Batch expiry risk alerts
- GET /api/inventory/expiry/reconciliation    Stock reconciliation (Admin only)

**Chatbot  /api/chat**
- POST /api/chat/query               Primary V2 chatbot query
- POST /api/chat/feedback            Submit feedback
- POST /api/chat/training/retrain    Trigger retraining
- /api/chat/old/...                  Legacy chatbot (fallback)

---

### Customer Portal (require `Authorization: Bearer <customerJWT>` where noted)

**Customer Auth  /api/customer**
- POST /api/customer/register           Register
- POST /api/customer/login              Login, returns JWT
- GET  /api/customer/profile       [?]  Profile
- PUT  /api/customer/profile       [?]  Update profile
- POST /api/customer/change-password [?]
- POST /api/customer/forgot-password
- POST /api/customer/reset-password

**Shop  /api/shop**
- GET  /api/shop/products                Catalog (search, category, OTC/Rx filter)
- GET  /api/shop/products/<id>           Product detail
- GET  /api/shop/products/featured       Featured products
- GET  /api/shop/categories              Categories list
- GET  /api/shop/search-suggestions      Autocomplete
- POST /api/shop/check-availability      Stock check for items array

**Cart  /api/customer/cart** [all require customerJWT]
- GET    /api/customer/cart
- POST   /api/customer/cart/add
- PUT    /api/customer/cart/update/<id>
- DELETE /api/customer/cart/remove/<id>
- DELETE /api/customer/cart/clear
- GET    /api/customer/cart/count

**Orders  /api/customer/orders** [all require customerJWT]
- POST /api/customer/checkout/validate
- POST /api/customer/orders/place        multipart/form-data (prescription file optional)
- GET  /api/customer/orders
- GET  /api/customer/orders/<id>
- GET  /api/customer/orders/<id>/track
- POST /api/customer/orders/<id>/cancel

---

## 6. FRONTEND ROUTING (App.js)

| Route | Component | Notes |
|---|---|---|
| / | DualLoginPage | Public landing |
| /login | LoginForm | Staff |
| /dashboard | Dashboard | Staff |
| /medicines | MedicineTable | Staff |
| /medicines/add | AddMedicine | Staff |
| /medicines/edit/:id | EditMedicine | Staff |
| /sales | SalesForm | Staff  single item POS |
| /sales/history | SalesHistory | Staff |
| /reports | Reports | Staff |
| /admin | AdminPanel | Admin only |
| /online-orders | OnlineOrders | Staff |
| /expiry-intelligence | ExpiryDashboard | Staff |
| /smart-replenishment | SmartReplenishment | Staff |
| /demand-analytics | DemandAnalytics | Staff |
| /dead-stock | DeadStockAnalytics | Staff  backend 404! |
| /customer/login | CustomerLogin | Customer |
| /customer/register | CustomerRegister | Customer |
| /shop | ProductCatalog | Customer |
| /product/:id | ProductDetails | Customer |
| /cart | ShoppingCart | Customer |
| /checkout | Checkout | Customer |
| /order-confirmation | OrderConfirmation | Customer |
| /customer/orders | CustomerDashboard | Customer  order list |
| /customer/orders/:orderId | CustomerDashboard | Customer  shows LIST not detail |
| /customer/orders/:orderId/track | OrderTracking | Customer |

---

## 7. AUTHENTICATION

### Staff
- Hashing: bcrypt (bcrypt.hashpw)
- Token: JWT signed with Config.JWT_SECRET_KEY
- Payload: { user_id, username, role, exp }  24h expiry
- localStorage key: 'token' and 'user'
- Axios: services/api.js  auto-attaches Authorization: Bearer
- Decorator: @token_required in auth_routes.py  injects current_user (User object)
- Role guard: @role_required('Admin')  checks current_user.role.role_name

### Customer
- Hashing: werkzeug.security (NOT bcrypt)
- Token: JWT signed with SECRET_KEY env var (default: 'your-secret-key-here')
- Payload: { customer_id, email, exp }  24h expiry
- localStorage key: 'customerToken'
- Axios: services/customerApi.js  auto-attaches Authorization: Bearer
- Decorator: @customer_token_required in customer_auth_routes.py  injects current_customer (Customer object)

> CRITICAL: Staff and Customer use different JWT secrets and different decorators. Never mix them.

---

## 8. KEY BUSINESS LOGIC

### FEFO Stock Allocation
- File: backend/services/inventory_service.py  InventoryService.allocate_stock_fefo()
- Called by: sales_routes.py (POS) and customer_order_routes.py (online orders)
- Locks Medicine + MedicineBatch rows with with_for_update()
- Allocates from earliest exp_date first
- Creates SaleBatchAllocation or OrderBatchAllocation records
- Updates medicine.quantity aggregate
- Raises InsufficientStockError if not enough valid batch stock
- Does NOT commit  caller must call db.session.commit()

### Prescription Workflow
1. Cart with Rx items ? customer warned
2. Checkout requires file upload
3. POST /api/customer/orders/place (multipart) saves file to backend/uploads/prescriptions/
4. Order: requires_prescription=True, prescription_status='Pending'
5. OCR should run in background thread  currently NOT triggered (gap)
6. Staff reviews at /online-orders
7. POST /api/staff/online-orders/<id>/review-prescription (action: 'approve' or 'reject')
8. Approve: prescription_status='Approved', order.status='Processing'
9. Reject: prescription_status='Rejected', order.status='Rejected' (notes mandatory)

### Delivery OTP
- Generated when order moves to 'Out for Delivery'  4-digit random stored in order.delivery_otp
- Required when staff marks as 'Delivered'  must match order.delivery_otp
- No notification system  OTP not sent to customer

### Replenishment Calculation
- Combines POS Sales + online orders (last 30d and 7d)
- Trend: INCREASING / DECREASING / STABLE / INSUFFICIENT DATA
- Priority: CRITICAL / HIGH / MEDIUM / NORMAL / NO ACTION
- Uses company.lead_time_days for reorder point

## 9. RESOLVED ARCHITECTURAL GAPS & CAPABILITIES

All legacy limitations and gaps identified during initial audits have been systematically addressed:

1. **Multi-Item POS & Sales:** Implemented `SaleItem` model and `SalesService.create_sale`. Cashiers can scan and ring up multiple line items simultaneously, calculate subtotal and tax, and allocate inventory atomically via FEFO.
2. **First-Expired, First-Out (FEFO) Allocation:** `InventoryService.allocate_stock_fefo` allocates medicine units from active batches ordered by earliest expiry date first (`exp_date ASC`), recording line-item batch linkages (`SaleBatchAllocation`, `OrderBatchAllocation`).
3. **Automated Procurement & Batch Creation:** When a purchase order is marked `Received`, `PurchaseService.update_status` creates or updates a `MedicineBatch` record and increments aggregate inventory atomically.
4. **Multi-Page Prescription Upload & Async OCR:** Customers can upload multi-page prescriptions during checkout. Pages are tracked in `prescription_pages`, and OCR extraction (`ocr_engine.py`) runs asynchronously in a daemon worker thread without blocking HTTP requests.
5. **Prescription Review & Multi-Page Viewer:** Staff can inspect, zoom, and navigate all prescription pages with extracted medicine matches in `PrescriptionViewerModal.jsx`, approving or rejecting with mandatory notes.
6. **Smart Replenishment Order Creation:** `POST /api/inventory/replenishment/order` accepts reorder suggestions and creates structured purchase orders with associated supplier lead times.
7. **Supplier Management:** `Supplier` model and `SupplierService` provide full CRUD operations, lead time tracking, and supplier directory APIs.
8. **Dead Stock Analytics:** `DeadStockAnalyzer` and `GET /api/inventory/dead-stock` identify expired, unsellable, and slow-moving items with dead stock carrying cost calculations.
9. **Delivery OTP Verification:** 4-digit cryptographically generated OTP displayed securely in the customer portal (`OrderDetails.jsx`) and verified by delivery personnel prior to completing delivery.
10. **Payment Gateway Integration:** Payment intents (`/api/payments/create-intent`) and simulated signature verification (`/api/payments/verify`) support Cash on Delivery, Cards, and UPI.
11. **Chatbot Knowledge Base & Intent Persistence:** `init_db.py` automatically initializes `drugs.json` knowledge base entries into `chatbot_kb`, and model retraining updates persist across sessions.
12. **Detailed Multi-Item Invoices:** `ReportService.generate_invoice_pdf` produces branded PDF invoices with itemized line items, batch identifiers, taxes, and dispensary details.

---

## 10. CONVENTIONS

- **Medicine Pricing:** `Medicine.price` represents the selling price. Cost price is tracked in `purchases.cost_price` and `medicine_batches.cost_price`.
- **Token Segregation:** 
  - Staff JWT stored in `localStorage['token']`, validated with `STAFF_JWT_SECRET_KEY` via `@token_required`.
  - Customer JWT stored in `localStorage['customerToken']`, validated with `CUSTOMER_JWT_SECRET_KEY` via `@customer_token_required`.
- **Global User Notifications:** All frontend alerts, confirmations, and prompts use `useAlert()` from `AlertContext` (`showAlert`, `showConfirm`, `showPrompt`).
- **File Assets:**
  - Prescriptions: `backend/uploads/prescriptions/` — served at `/uploads/prescriptions/<filename>`
  - Medicine images: `backend/static/uploads/medicines/` — served at `/uploads/medicines/<filename>`
- **Database Migrations:** All schema changes must be applied via Flask-Migrate / Alembic migrations.
- **Service Layer Architecture:** Controller routes remain thin; business logic is encapsulated in `backend/services/`.
- **State Management:**
  - Server state: TanStack React Query (`useQuery`, `useMutation`).
  - Client state: Zustand stores (`useAuthStore`, `usePosCartStore`, `useCustomerCartStore`).

---

## 11. SETUP & VERIFICATION SEQUENCE

```bash
# 1. Environment files
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# 2. Create PostgreSQL database
python create_database.py

# 3. Apply database migrations
flask db upgrade

# 4. Seed core roles, admin account, and medical chatbot knowledge base
python init_db.py

# 5. Seed medicine catalog with multi-batch stock
python seed_pharmacy_catalog.py

# 6. Run backend test suite (Pytest)
python -m pytest tests/

# 7. Run backend linter (Ruff)
python -m ruff check services/ routes/ models/

# 8. Start backend server
python app.py

# 9. In frontend directory:
npm test -- --watchAll=false
npm run build
npm start
```

Backend API: `http://localhost:5000`  
Frontend Portal: `http://localhost:3000`  
CORS Whitelist: `http://localhost:3000`, `http://localhost:5000`

---

## 12. ARCHITECTURAL HIGHLIGHTS & BEST PRACTICES

- **Atomicity & Row Locking:** Inventory-modifying operations (POS sales, stock deductions, batch updates) utilize `with_for_update()` to prevent race conditions during concurrent transactions.
- **Code Quality & CI Readiness:**
  - Backend adheres to Ruff linting (`pyproject.toml`) and 100% passing Pytest test coverage across services.
  - Frontend utilizes React 18 Suspense with `React.lazy` chunks for heavy reporting modules and Jest + Testing Library tests for utilities, stores, and custom hooks.

