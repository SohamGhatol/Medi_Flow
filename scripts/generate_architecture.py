import os
from playwright.sync_api import sync_playwright

output_dir = os.path.abspath("project_documentation")
os.makedirs(output_dir, exist_ok=True)

html_architecture = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Medi-Flow System Architecture</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 2800px;
    height: 1575px;
    background-color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    color: #0f172a;
    position: relative;
    overflow: hidden;
  }

  /* Background Grid Pattern */
  .grid-bg {
    position: absolute;
    inset: 0;
    background-image: radial-gradient(#e2e8f0 1.2px, transparent 1.2px);
    background-size: 28px 28px;
    opacity: 0.6;
    pointer-events: none;
  }

  .canvas {
    position: relative;
    width: 2800px;
    height: 1575px;
    padding: 34px 48px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }

  /* Header */
  .header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 2px solid #e2e8f0;
    padding-bottom: 18px;
  }
  .header-left {
    display: flex;
    align-items: center;
    gap: 18px;
  }
  .logo-badge {
    background: #0f172a;
    color: #ffffff;
    font-weight: 800;
    font-size: 22px;
    padding: 8px 16px;
    border-radius: 9px;
    letter-spacing: 1px;
  }
  .header-titles h1 {
    font-size: 30px;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: -0.5px;
  }
  .header-titles p {
    font-size: 14.5px;
    color: #475569;
    font-weight: 500;
    margin-top: 3px;
  }
  .header-badges {
    display: flex;
    gap: 10px;
  }
  .tech-pill {
    font-size: 12.5px;
    font-weight: 600;
    padding: 6px 13px;
    border-radius: 20px;
    background: #f1f5f9;
    color: #334155;
    border: 1px solid #cbd5e1;
  }
  .tech-pill.primary {
    background: #eff6ff;
    color: #1d4ed8;
    border-color: #bfdbfe;
  }
  .tech-pill.accent {
    background: #f0fdf4;
    color: #15803d;
    border-color: #bbf7d0;
  }

  /* Main Layout */
  .architecture-body {
    display: flex;
    flex-direction: column;
    gap: 16px;
    flex: 1;
    margin-top: 16px;
  }

  /* Section Containers */
  .layer-container {
    background: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 12px;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.03), 0 2px 4px -2px rgba(0, 0, 0, 0.02);
    position: relative;
    padding: 14px 18px 16px 18px;
  }
  .layer-label {
    position: absolute;
    top: -11px;
    left: 24px;
    background: #ffffff;
    padding: 2px 14px;
    font-size: 12.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    border-radius: 6px;
    display: flex;
    align-items: center;
    gap: 6px;
  }

  /* Specific Layer Color Themes */
  .layer-client { border-color: #93c5fd; }
  .layer-client .layer-label { color: #1d4ed8; border: 1px solid #bfdbfe; background: #eff6ff; }

  .layer-gateway { border-color: #c4b5fd; }
  .layer-gateway .layer-label { color: #5b21b6; border: 1px solid #ddd6fe; background: #f5f3ff; }

  .layer-services { border-color: #99f6e4; }
  .layer-services .layer-label { color: #0f766e; border: 1px solid #99f6e4; background: #f0fdfa; }

  .layer-ai { border-color: #fbcfe8; }
  .layer-ai .layer-label { color: #be185d; border: 1px solid #fbcfe8; background: #fdf2f8; }

  .layer-data { border-color: #a7f3d0; }
  .layer-data .layer-label { color: #047857; border: 1px solid #a7f3d0; background: #ecfdf5; }

  /* Client Tier Cards */
  .client-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 18px;
    margin-top: 4px;
  }
  .client-card {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 9px;
    padding: 12px 16px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .client-card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 5px;
  }
  .client-title {
    font-size: 15.5px;
    font-weight: 700;
    color: #0f172a;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .role-tag {
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    padding: 2.5px 7px;
    border-radius: 4px;
    letter-spacing: 0.5px;
  }
  .role-customer { background: #dbeafe; color: #1e40af; }
  .role-staff { background: #ccfbf1; color: #115e59; }
  .role-admin { background: #ede9fe; color: #5b21b6; }

  .feature-list {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    margin-top: 2px;
  }
  .feature-tag {
    font-size: 11.5px;
    font-weight: 500;
    background: #ffffff;
    color: #334155;
    border: 1px solid #cbd5e1;
    padding: 2.5px 7px;
    border-radius: 4px;
  }
  .feature-tag.highlight {
    background: #f1f5f9;
    font-weight: 600;
  }
  .stack-footer {
    font-size: 10.5px;
    color: #64748b;
    margin-top: 2px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  }

  /* Flow Connector Bar */
  .flow-connector {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 16px;
    margin: -4px 0;
    height: 24px;
    position: relative;
  }
  .flow-line {
    flex: 1;
    height: 1.5px;
    background: #cbd5e1;
  }
  .flow-badge {
    background: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 14px;
    padding: 2px 14px;
    font-size: 11px;
    font-weight: 700;
    color: #475569;
    display: flex;
    align-items: center;
    gap: 8px;
    box-shadow: 0 1px 2px rgba(0,0,0,0.05);
  }
  .flow-arrow-down {
    width: 0;
    height: 0;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 6px solid #475569;
  }

  /* API Gateway Layer */
  .gateway-grid {
    display: grid;
    grid-template-columns: 1.15fr 1.6fr 1.1fr;
    gap: 16px;
    margin-top: 4px;
  }
  .gateway-block {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 9px;
    padding: 10px 14px;
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .gateway-block-title {
    font-size: 13.5px;
    font-weight: 700;
    color: #334155;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .blueprint-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
  }
  .bp-chip {
    font-size: 10.5px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    padding: 2.5px 6px;
    border-radius: 4px;
    color: #0f172a;
    font-weight: 600;
  }

  /* Middle Split: Core Logic vs AI/ML Pipelines */
  .middle-row {
    display: grid;
    grid-template-columns: 1.8fr 1.2fr;
    gap: 18px;
  }

  /* Core Services Grid */
  .services-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin-top: 4px;
  }
  .service-card {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 10px 12px;
    display: flex;
    flex-direction: column;
    gap: 3px;
  }
  .service-card h4 {
    font-size: 13px;
    font-weight: 700;
    color: #0f172a;
  }
  .service-card p {
    font-size: 11px;
    color: #475569;
    line-height: 1.35;
  }
  .service-meta {
    font-size: 10px;
    font-weight: 600;
    color: #0f766e;
    margin-top: 2px;
  }

  /* AI/ML Grid */
  .ai-grid {
    display: grid;
    grid-template-columns: 1fr;
    gap: 8px;
    margin-top: 4px;
  }
  .ai-card {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 9px 12px;
    display: flex;
    flex-direction: column;
    gap: 3px;
  }
  .ai-card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .ai-card h4 {
    font-size: 13px;
    font-weight: 700;
    color: #0f172a;
  }
  .ai-badge {
    font-size: 9.5px;
    font-weight: 700;
    background: #fce7f3;
    color: #be185d;
    padding: 2px 6px;
    border-radius: 4px;
    text-transform: uppercase;
  }
  .ai-card p {
    font-size: 11px;
    color: #475569;
    line-height: 1.35;
  }

  /* Data & Storage Grid */
  .data-grid {
    display: grid;
    grid-template-columns: 2.15fr 1fr 1fr;
    gap: 16px;
    margin-top: 4px;
  }
  .db-block {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 9px;
    padding: 10px 14px;
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .db-title {
    font-size: 13.5px;
    font-weight: 700;
    color: #065f46;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .table-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 4px;
  }
  .table-chip {
    font-size: 10.5px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    padding: 2px 5px;
    border-radius: 4px;
    color: #1e293b;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  /* Footer / Legend */
  .footer-legend {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-top: 1.5px solid #e2e8f0;
    padding-top: 10px;
    font-size: 11.5px;
    color: #64748b;
  }
  .legend-items {
    display: flex;
    gap: 18px;
    align-items: center;
  }
  .legend-item {
    display: flex;
    align-items: center;
    gap: 6px;
    font-weight: 600;
  }
  .legend-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
  }
</style>
</head>
<body>
<div class="grid-bg"></div>

<div class="canvas">
  <!-- Header -->
  <div class="header">
    <div class="header-left">
      <div class="logo-badge">MEDI-FLOW</div>
      <div class="header-titles">
        <h1>Enterprise System Architecture Blueprint</h1>
        <p>Comprehensive Multi-Tier Pharmacy Management System & E-Commerce Platform with AI-Powered Prescription OCR & Expert Decision Engine</p>
      </div>
    </div>
    <div class="header-badges">
      <span class="tech-pill primary">React 18 SPA (Vite/Tailwind)</span>
      <span class="tech-pill primary">Flask 2.3.2 Python REST API</span>
      <span class="tech-pill accent">PostgreSQL + SQLAlchemy FIFO Batches</span>
      <span class="tech-pill">PyTesseract + OpenCV OCR</span>
      <span class="tech-pill">Medical Expert Chatbot V2</span>
      <span class="tech-pill">Dual JWT & RBAC</span>
    </div>
  </div>

  <div class="architecture-body">
    <!-- LAYER 1: CLIENT & USER INTERFACE TIER -->
    <div class="layer-container layer-client">
      <div class="layer-label">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><rect x="2" y="3" width="20" height="14" rx="2" ry="2"></rect><line x1="8" y1="21" x2="16" y2="21"></line><line x1="12" y1="17" x2="12" y2="21"></line></svg>
        Tier 1: Client & Presentation Tier (React 18 Single-Page Application)
      </div>

      <div class="client-grid">
        <!-- Customer Portal -->
        <div class="client-card">
          <div class="client-card-header">
            <span class="client-title">Customer E-Commerce Web App</span>
            <span class="role-tag role-customer">Role: Customer</span>
          </div>
          <div class="feature-list">
            <span class="feature-tag highlight">Catalog & Categories</span>
            <span class="feature-tag">Live Search Suggestions</span>
            <span class="feature-tag highlight">Cart & Multi-Step Checkout</span>
            <span class="feature-tag">Multi-Page Prescription Upload</span>
            <span class="feature-tag highlight">Real-Time Order Timeline</span>
            <span class="feature-tag">Secure 4-Digit Delivery OTP</span>
            <span class="feature-tag highlight">Chatbot V2 Floating Widget</span>
          </div>
          <div class="stack-footer">State & Comms: Zustand (customerStore, cartStore) • React Query • Axios Client</div>
        </div>

        <!-- Staff POS Portal -->
        <div class="client-card">
          <div class="client-card-header">
            <span class="client-title">Staff POS & Order Fulfillment</span>
            <span class="role-tag role-staff">Role: Staff / Pharmacist</span>
          </div>
          <div class="feature-list">
            <span class="feature-tag highlight">High-Velocity Point-of-Sale (POS)</span>
            <span class="feature-tag">Barcode & Live Medicine Lookup</span>
            <span class="feature-tag highlight">Pharmacist Prescription Review Desk</span>
            <span class="feature-tag">Side-by-Side OCR Verification</span>
            <span class="feature-tag highlight">Online Orders Management</span>
            <span class="feature-tag">Inline Status & Delivery OTP Check</span>
            <span class="feature-tag">Sales History & Receipt Reprint</span>
          </div>
          <div class="stack-footer">State & Comms: Zustand (authStore) • AlertContext • Sticky Responsive Tables</div>
        </div>

        <!-- Management & Analytics Suite -->
        <div class="client-card">
          <div class="client-card-header">
            <span class="client-title">Management & Analytics Suite</span>
            <span class="role-tag role-admin">Role: Manager / Admin</span>
          </div>
          <div class="feature-list">
            <span class="feature-tag highlight">Executive KPI Dashboard</span>
            <span class="feature-tag">Smart Replenishment Forecaster</span>
            <span class="feature-tag highlight">1-Click Purchase Order Generator</span>
            <span class="feature-tag">Multi-Tier Expiry Intelligence (&lt;30d/60d)</span>
            <span class="feature-tag highlight">Dead Stock & Capital Lockup Analysis</span>
            <span class="feature-tag">Demand Trend & Heatmaps</span>
            <span class="feature-tag">Admin Panel: Users, Roles, Suppliers</span>
          </div>
          <div class="stack-footer">Visualization: Chart.js (react-chartjs-2) • Lucide Icons • ReportLab PDF Invoices</div>
        </div>
      </div>
    </div>

    <!-- CONNECTOR: CLIENT TO GATEWAY -->
    <div class="flow-connector">
      <div class="flow-line"></div>
      <div class="flow-badge">
        <span class="flow-arrow-down"></span>
        <span>HTTPS JSON REST APIs • Multipart Rx Image Streams • Bearer JWT Header Authorization</span>
        <span class="flow-arrow-down"></span>
      </div>
      <div class="flow-line"></div>
    </div>

    <!-- LAYER 2: API GATEWAY & SECURITY TIER -->
    <div class="layer-container layer-gateway">
      <div class="layer-label">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
        Tier 2: API Gateway, Security & Routing Tier (Flask 2.3 Application Server)
      </div>

      <div class="gateway-grid">
        <!-- Security & Auth -->
        <div class="gateway-block">
          <div class="gateway-block-title">Security & Token Authentication</div>
          <div class="feature-list">
            <span class="feature-tag highlight">Dual Secret JWT Architecture</span>
            <span class="feature-tag">CUSTOMER_JWT_SECRET_KEY</span>
            <span class="feature-tag">STAFF_JWT_SECRET_KEY</span>
            <span class="feature-tag highlight">RBAC: @role_required (Admin, Manager, Staff)</span>
            <span class="feature-tag">Bcrypt Salted Hash</span>
            <span class="feature-tag">Flask-Limiter Rate Guard</span>
          </div>
        </div>

        <!-- Blueprint Routing -->
        <div class="gateway-block">
          <div class="gateway-block-title">Modular Flask Blueprints (API Routing Engine)</div>
          <div class="blueprint-chips">
            <span class="bp-chip">/api/customer/orders</span>
            <span class="bp-chip">/api/customer/cart</span>
            <span class="bp-chip">/api/shop/*</span>
            <span class="bp-chip">/api/staff/online-orders</span>
            <span class="bp-chip">/api/sales/* (POS)</span>
            <span class="bp-chip">/api/medicines/*</span>
            <span class="bp-chip">/api/inventory/replenishment</span>
            <span class="bp-chip">/api/inventory/expiry</span>
            <span class="bp-chip">/api/inventory/dead-stock</span>
            <span class="bp-chip">/api/demand/*</span>
            <span class="bp-chip">/api/chat/query (V2)</span>
            <span class="bp-chip">/api/admin/*</span>
          </div>
        </div>

        <!-- Middleware & Interceptors -->
        <div class="gateway-block">
          <div class="gateway-block-title">Middleware & Error Handling Pipeline</div>
          <div class="feature-list">
            <span class="feature-tag highlight">Flask-CORS (Cross-Origin Resource Sharing)</span>
            <span class="feature-tag">Uniform AppError Exception Hierarchy</span>
            <span class="feature-tag">Standardized RFC-7807 JSON Error Responses</span>
            <span class="feature-tag">Automatic DB Session Rollback on Exception</span>
          </div>
        </div>
      </div>
    </div>

    <!-- CONNECTOR: GATEWAY TO SERVICES -->
    <div class="flow-connector">
      <div class="flow-line"></div>
      <div class="flow-badge">
        <span class="flow-arrow-down"></span>
        <span>Internal Python Controller Dispatch • Injected current_user / current_customer Claims • Service Facades</span>
        <span class="flow-arrow-down"></span>
      </div>
      <div class="flow-line"></div>
    </div>

    <!-- MIDDLE ROW: CORE SERVICES + AI/ML PIPELINES -->
    <div class="middle-row">
      <!-- LAYER 3: CORE APPLICATION & BUSINESS SERVICES -->
      <div class="layer-container layer-services">
        <div class="layer-label">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polygon points="12 2 2 7 12 12 22 7 12 2"></polygon><polyline points="2 17 12 22 22 17"></polyline><polyline points="2 12 12 17 22 12"></polyline></svg>
          Tier 3A: Core Application & Domain Services (Business Logic)
        </div>

        <div class="services-grid">
          <div class="service-card">
            <h4>Order Lifecycle Service</h4>
            <p>Manages order state machine: Pending Review &rarr; Processing &rarr; Out for Delivery &rarr; Delivered. Issues secure 4-digit OTP via secrets module.</p>
            <div class="service-meta">OrderService.change_status()</div>
          </div>
          <div class="service-card">
            <h4>POS Retail Billing Service</h4>
            <p>High-speed atomic sales processing. Calculates subtotals, itemized taxes, cashier attribution, and triggers live stock deductions.</p>
            <div class="service-meta">SalesService.create_sale()</div>
          </div>
          <div class="service-card">
            <h4>FIFO Batch Allocation Engine</h4>
            <p>Pessimistic row locking (with_for_update). Depletes earliest expiring batches first across sales & orders. Preserves stock invariants.</p>
            <div class="service-meta">order_batch_allocations (FIFO)</div>
          </div>
          <div class="service-card">
            <h4>Prescription Review Desk</h4>
            <p>Pharmacist approval/rejection gate. Enforces one-way state transitions and persists staff review audit trails.</p>
            <div class="service-meta">OrderService.review_prescription()</div>
          </div>
          <div class="service-card">
            <h4>Smart Replenishment Engine</h4>
            <p>7-day & 30-day moving average demand forecasting. Calculates Reorder Point (ROP = LeadTime &times; Velocity + SafetyStock) & 1-click PO creation.</p>
            <div class="service-meta">ReplenishmentService</div>
          </div>
          <div class="service-card">
            <h4>Expiry & Dead Stock Analytics</h4>
            <p>Scans batch expiry dates across tiers (&lt;30d, &lt;60d, &lt;90d). Tracks zero-velocity inventory (&gt;90d) and calculates capital lockup.</p>
            <div class="service-meta">ExpiryService • DeadStockService</div>
          </div>
        </div>
      </div>

      <!-- LAYER 3B: AI / ML & INTELLIGENCE ENGINES -->
      <div class="layer-container layer-ai">
        <div class="layer-label">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 2a10 10 0 1 0 10 10H12V2z"></path><path d="M12 12L2.1 12.5"></path><path d="M12 12l4.5 8"></path></svg>
          Tier 3B: AI / ML & Decision Intelligence Pipelines
        </div>

        <div class="ai-grid">
          <div class="ai-card">
            <div class="ai-card-header">
              <h4>Prescription OCR & Recognition Pipeline</h4>
              <span class="ai-badge">OCR + NLP</span>
            </div>
            <p><b>Preprocess:</b> OpenCV (cv2) Grayscale, Gaussian Threshold & Denoise.<br>
            <b>OCR Core:</b> PyTesseract Engine extracts raw multi-page handwritten/typed text.<br>
            <b>NLP Entity Matcher:</b> Fuzzy string matching (Levenshtein) matches medicine names, strengths, dosages, frequencies with catalog confidence scoring.</p>
          </div>

          <div class="ai-card">
            <div class="ai-card-header">
              <h4>Medical Expert Chatbot V2</h4>
              <span class="ai-badge">Expert System + NLP</span>
            </div>
            <p><b>Rule-Based AI:</b> Forward/Backward chaining medical decision tree.<br>
            <b>NLP Pipeline:</b> spaCy & NLTK intent classification (95%+ accuracy) with typo tolerance.<br>
            <b>Safety Engine:</b> Drug-drug interaction alerts, pediatric dosage adjustments, contraindication checks, and self-learning feedback loop (chatbot_kb).</p>
          </div>
        </div>
      </div>
    </div>

    <!-- CONNECTOR: SERVICES TO DATA -->
    <div class="flow-connector">
      <div class="flow-line"></div>
      <div class="flow-badge">
        <span class="flow-arrow-down"></span>
        <span>SQLAlchemy 3.0 ORM Sessions • Pessimistic Row Locking (SELECT FOR UPDATE) • Disk Asset Streams</span>
        <span class="flow-arrow-down"></span>
      </div>
      <div class="flow-line"></div>
    </div>

    <!-- LAYER 4: PERSISTENCE, DATA STORAGE & INTEGRATIONS TIER -->
    <div class="layer-container layer-data">
      <div class="layer-label">
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><ellipse cx="12" cy="5" rx="9" ry="3"></ellipse><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"></path><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path></svg>
        Tier 4: Persistence, Database & External Integration Tier
      </div>

      <div class="data-grid">
        <!-- Relational Database -->
        <div class="db-block">
          <div class="db-title">
            <span>PostgreSQL 15+ Relational Database (SQLAlchemy ORM + Alembic Migrations)</span>
            <span style="font-size:11px; color:#047857; font-weight:600;">ACID Transactions • SELECT FOR UPDATE Locks</span>
          </div>
          <div class="table-grid">
            <span class="table-chip">users & roles</span>
            <span class="table-chip">customers</span>
            <span class="table-chip">medicines</span>
            <span class="table-chip">medicine_batches</span>
            <span class="table-chip">sales & sale_items</span>
            <span class="table-chip">sale_batch_alloc</span>
            <span class="table-chip">orders & order_items</span>
            <span class="table-chip">order_batch_alloc</span>
            <span class="table-chip">order_status_history</span>
            <span class="table-chip">cart_items</span>
            <span class="table-chip">purchases</span>
            <span class="table-chip">companies & suppliers</span>
            <span class="table-chip">prescription_ocr_results</span>
            <span class="table-chip">prescription_extractions</span>
            <span class="table-chip">chatbot_kb</span>
            <span class="table-chip">chatbot_logs</span>
          </div>
        </div>

        <!-- Local File Vault -->
        <div class="db-block">
          <div class="db-title">
            <span>Secure File Vault</span>
            <span style="font-size:11px; color:#475569; font-weight:600;">Local Disk</span>
          </div>
          <div class="feature-list" style="margin-top:2px;">
            <span class="feature-tag">uploads/prescriptions/</span>
            <span class="feature-tag">uploads/medicines/</span>
            <span class="feature-tag">Multi-Page Blob Endpoints</span>
            <span class="feature-tag">MIME & Ext Security Filters</span>
          </div>
        </div>

        <!-- Document & Notification Dispatcher -->
        <div class="db-block">
          <div class="db-title">
            <span>Document & Notify</span>
            <span style="font-size:11px; color:#475569; font-weight:600;">Async / I/O</span>
          </div>
          <div class="feature-list" style="margin-top:2px;">
            <span class="feature-tag highlight">ReportLab PDF Invoice Engine</span>
            <span class="feature-tag">Simulated SMS/Email Dispatcher</span>
            <span class="feature-tag">Delivery OTP Dispatch (Secrets)</span>
            <span class="feature-tag">CSV / Excel Reporting Export</span>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- Footer / Legend -->
  <div class="footer-legend">
    <div class="legend-items">
      <span style="font-weight:700; color:#0f172a;">Architecture Legend:</span>
      <div class="legend-item"><span class="legend-dot" style="background:#2563eb;"></span>Client Tier (React 18)</div>
      <div class="legend-item"><span class="legend-dot" style="background:#7c3aed;"></span>Gateway & Auth Tier (JWT/RBAC)</div>
      <div class="legend-item"><span class="legend-dot" style="background:#0d9488;"></span>Core Domain Services (Business Logic)</div>
      <div class="legend-item"><span class="legend-dot" style="background:#e11d48;"></span>AI / ML & OCR Intelligence Pipelines</div>
      <div class="legend-item"><span class="legend-dot" style="background:#059669;"></span>PostgreSQL Database & File Vault</div>
    </div>
    <div>
      <span>Medi-Flow Systems Architecture Specification v2.4 • Verified against production codebase</span>
    </div>
  </div>
</div>

</body>
</html>
"""

html_path = os.path.join(output_dir, "system_architecture.html")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_architecture)

print(f"Saved HTML architecture template: {html_path}")

# Render to PNG using Playwright
png_path = os.path.join(output_dir, "system_architecture.png")
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 2800, "height": 1575}, device_scale_factor=1.5)
    page.goto(f"file:///{html_path.replace(os.sep, '/')}")
    page.screenshot(path=png_path, full_page=True)
    browser.close()

print(f"Generated {png_path} - Size: {os.path.getsize(png_path)} bytes")
