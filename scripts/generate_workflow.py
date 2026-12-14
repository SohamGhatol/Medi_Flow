import os
from playwright.sync_api import sync_playwright

output_dir = os.path.abspath("project_documentation")
os.makedirs(output_dir, exist_ok=True)

html_workflow = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Medi-Flow Operational Workflow</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 2600px;
    height: 3500px;
    background-color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    color: #0f172a;
    position: relative;
  }

  /* Grid pattern */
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
    width: 2600px;
    height: 3500px;
    padding: 36px 48px;
    display: flex;
    flex-direction: column;
  }

  /* Header */
  .header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 2px solid #e2e8f0;
    padding-bottom: 18px;
    margin-bottom: 24px;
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

  /* Legend */
  .legend-bar {
    display: flex;
    gap: 20px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 8px 16px;
    align-items: center;
    font-size: 12px;
    font-weight: 600;
  }
  .legend-chip {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .legend-symbol {
    width: 14px;
    height: 14px;
    border-radius: 3px;
  }
  .sym-start { background: #0f172a; border-radius: 10px; }
  .sym-process { background: #eff6ff; border: 1.5px solid #3b82f6; }
  .sym-decision { background: #fffbeb; border: 1.5px solid #f59e0b; transform: rotate(45deg); width: 10px; height: 10px; }
  .sym-ai { background: #fdf2f8; border: 1.5px solid #ec4899; }
  .sym-success { background: #ecfdf5; border: 1.5px solid #10b981; }
  .sym-error { background: #fef2f2; border: 1.5px solid #ef4444; }
  .sym-db { background: #f0fdfa; border: 1.5px solid #14b8a6; }

  /* Workflow Grid (3 Swimlanes / Tracks) */
  .swimlanes-container {
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 24px;
    flex: 1;
    position: relative;
  }

  .swimlane {
    background: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 14px;
    padding: 20px 22px;
    display: flex;
    flex-direction: column;
    gap: 16px;
    position: relative;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.03);
  }
  .lane-header {
    border-bottom: 2px solid #e2e8f0;
    padding-bottom: 12px;
    margin-bottom: 4px;
  }
  .lane-title {
    font-size: 18px;
    font-weight: 800;
    color: #0f172a;
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .lane-subtitle {
    font-size: 12px;
    color: #64748b;
    margin-top: 2px;
    font-weight: 500;
  }

  /* Node Styles */
  .node {
    background: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 10px;
    padding: 12px 16px;
    display: flex;
    flex-direction: column;
    gap: 4px;
    position: relative;
    box-shadow: 0 2px 4px rgba(0,0,0,0.03);
  }
  .node-title {
    font-size: 13.5px;
    font-weight: 700;
    color: #0f172a;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .node-desc {
    font-size: 11.5px;
    color: #475569;
    line-height: 1.4;
  }
  .node-code {
    font-size: 10.5px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    background: #f1f5f9;
    padding: 2px 6px;
    border-radius: 4px;
    color: #334155;
    margin-top: 2px;
    width: fit-content;
  }

  /* Node Variants */
  .node-start {
    background: #0f172a;
    color: #ffffff;
    border-color: #0f172a;
    border-radius: 30px;
    padding: 10px 20px;
    text-align: center;
  }
  .node-start .node-title {
    color: #ffffff;
    justify-content: center;
    font-size: 14px;
  }

  .node-end-success {
    background: #ecfdf5;
    border: 2px solid #059669;
    border-radius: 30px;
    padding: 10px 20px;
    text-align: center;
  }
  .node-end-success .node-title {
    color: #065f46;
    justify-content: center;
    font-size: 14px;
  }

  .node-end-error {
    background: #fef2f2;
    border: 2px solid #dc2626;
    border-radius: 30px;
    padding: 10px 20px;
    text-align: center;
  }
  .node-end-error .node-title {
    color: #991b1b;
    justify-content: center;
    font-size: 14px;
  }

  .node-process {
    background: #f8fafc;
    border-color: #93c5fd;
  }
  .node-process .node-title { color: #1e40af; }

  .node-decision {
    background: #fffbeb;
    border: 2px solid #f59e0b;
    border-radius: 12px;
  }
  .node-decision .node-title {
    color: #b45309;
    font-size: 13.5px;
  }

  .node-ai {
    background: #fdf2f8;
    border: 1.5px solid #f472b6;
  }
  .node-ai .node-title { color: #9d174d; }

  .node-hub {
    background: #f0fdfa;
    border: 2px solid #0d9488;
  }
  .node-hub .node-title { color: #0f766e; }

  /* Connectors & Arrows */
  .arrow-down {
    display: flex;
    flex-direction: column;
    align-items: center;
    margin: -6px 0;
  }
  .arrow-line {
    width: 2px;
    height: 16px;
    background: #94a3b8;
  }
  .arrow-head {
    width: 0;
    height: 0;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 7px solid #64748b;
  }
  .branch-label {
    font-size: 10.5px;
    font-weight: 700;
    padding: 1px 8px;
    border-radius: 10px;
    margin: 2px 0;
    text-transform: uppercase;
  }
  .branch-yes { background: #dcfce7; color: #15803d; border: 1px solid #86efac; }
  .branch-no { background: #fee2e2; color: #b91c1c; border: 1px solid #fca5a5; }

  /* Cross Track Sync Callout Box */
  .sync-banner {
    grid-column: span 3;
    background: #f0fdfa;
    border: 2px dashed #0d9488;
    border-radius: 12px;
    padding: 14px 24px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    box-shadow: 0 4px 6px -1px rgba(13, 148, 136, 0.05);
  }
  .sync-title {
    font-size: 15px;
    font-weight: 800;
    color: #0f766e;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .sync-desc {
    font-size: 12px;
    color: #134e4a;
    font-weight: 500;
  }

  /* Footer */
  .footer {
    border-top: 2px solid #e2e8f0;
    padding-top: 14px;
    margin-top: 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 12px;
    color: #64748b;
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
        <h1>Comprehensive End-to-End Operational Workflow</h1>
        <p>Complete Trace of E-Commerce Prescription Verification, High-Concurrency POS Checkout, and Closed-Loop Replenishment</p>
      </div>
    </div>

    <!-- Legend -->
    <div class="legend-bar">
      <div class="legend-chip"><span class="legend-symbol sym-start"></span> Start / Terminal</div>
      <div class="legend-chip"><span class="legend-symbol sym-process"></span> Client & Server Process</div>
      <div class="legend-chip"><span class="legend-symbol sym-decision"></span> Decision Diamond</div>
      <div class="legend-chip"><span class="legend-symbol sym-ai"></span> AI / OCR / NLP Pipeline</div>
      <div class="legend-chip"><span class="legend-symbol sym-db"></span> FIFO Batch Transaction</div>
      <div class="legend-chip"><span class="legend-symbol sym-success"></span> Completed Outcome</div>
      <div class="legend-chip"><span class="legend-symbol sym-error"></span> Rejection / Fallback</div>
    </div>
  </div>

  <!-- Main Swimlane Container -->
  <div class="swimlanes-container">

    <!-- ==================== TRACK 1: CUSTOMER E-COMMERCE & CHECKOUT ==================== -->
    <div class="swimlane">
      <div class="lane-header">
        <div class="lane-title">
          <span style="color:#2563eb;">Track 1:</span> Customer E-Commerce Journey
        </div>
        <div class="lane-subtitle">Storefront browsing, cart validation, multi-step checkout & prescription submission</div>
      </div>

      <!-- Node 1: Start -->
      <div class="node node-start">
        <div class="node-title">CUSTOMER ENTERS STOREFRONT</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 2: Catalog -->
      <div class="node node-process">
        <div class="node-title">1. Browse Catalog & Search Suggestions</div>
        <div class="node-desc">Customer queries medicines by category, brand, or therapeutic use. Fuzzy search endpoint returns live suggestions.</div>
        <div class="node-code">GET /api/shop/products • /api/shop/search-suggestions</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 3: Add to Cart -->
      <div class="node node-process">
        <div class="node-title">2. Add to Shopping Cart</div>
        <div class="node-desc">Items added to customer cart with requested quantities. Live stock check validates requested count against batch inventory.</div>
        <div class="node-code">POST /api/customer/cart/add (cart_items)</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 4: Initiate Checkout -->
      <div class="node node-process">
        <div class="node-title">3. Initiate Multi-Step Checkout</div>
        <div class="node-desc">Customer enters delivery shipping address, contacts, and chooses payment method (Cash on Delivery or Online).</div>
        <div class="node-code">POST /api/customer/checkout/validate</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 5: Decision Rx Required -->
      <div class="node node-decision">
        <div class="node-title">
          <span>Cart Requires Prescription?</span>
          <span style="font-size:11px; font-weight:700;">requires_prescription</span>
        </div>
        <div class="node-desc">Evaluates if any cart item is flagged as Schedule H / Prescription-only medicine.</div>
      </div>

      <!-- Branching: YES vs NO -->
      <div style="display:grid; grid-template-columns: 1fr 1fr; gap:12px; margin-top:-6px;">
        <!-- Branch NO -->
        <div style="display:flex; flex-direction:column; align-items:center;">
          <span class="branch-label branch-no">NO (OTC Only)</span>
          <div class="arrow-head" style="margin-bottom:6px;"></div>
          <div class="node node-process" style="width:100%;">
            <div class="node-title">Bypass Rx Review</div>
            <div class="node-desc">Order proceeds directly with status: <b>Processing</b>. Prescription review skipped.</div>
            <div class="node-code">status = 'Processing'</div>
          </div>
        </div>

        <!-- Branch YES -->
        <div style="display:flex; flex-direction:column; align-items:center;">
          <span class="branch-label branch-yes">YES (Rx Required)</span>
          <div class="arrow-head" style="margin-bottom:6px;"></div>
          <div class="node node-process" style="width:100%;">
            <div class="node-title">Prescription Upload</div>
            <div class="node-desc">Uploads multi-page Rx file (PNG, JPG, PDF). Max 5 files validated by MIME & extension.</div>
            <div class="node-code">uploads/prescriptions/&lt;uuid&gt;</div>
          </div>
        </div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 6: Order Placement -->
      <div class="node node-process">
        <div class="node-title">4. Create Order Record</div>
        <div class="node-desc">Order persisted in DB. If prescription uploaded, initial status is set to <b>Pending Review</b>. Initial history logged.</div>
        <div class="node-code">POST /api/customer/orders/place (orders table)</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 7: Customer Waiting Notification -->
      <div class="node node-process">
        <div class="node-title">5. Order Tracking & Notifications</div>
        <div class="node-desc">Customer redirected to real-time Tracking page. Notification issued: "Prescription under pharmacist review".</div>
        <div class="node-code">GET /api/customer/orders/:id/track</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <div class="node node-hub" style="text-align:center;">
        <div class="node-title" style="justify-content:center;">HANDOFF TO PHARMACIST DESK &rarr;</div>
        <div class="node-desc">Prescription stream and OCR extraction transferred to Pharmacist Review Desk in Track 2.</div>
      </div>
    </div>

    <!-- ==================== TRACK 2: PHARMACIST DESK, OCR & DELIVERY OTP ==================== -->
    <div class="swimlane">
      <div class="lane-header">
        <div class="lane-title">
          <span style="color:#7c3aed;">Track 2:</span> Pharmacist Review & Delivery OTP
        </div>
        <div class="lane-subtitle">AI-assisted OCR validation, one-way review gate, dispatch & OTP PIN handoff</div>
      </div>

      <!-- Node 8: OCR Pipeline Execution -->
      <div class="node node-ai">
        <div class="node-title">
          <span>AI Prescription OCR Pipeline</span>
          <span style="font-size:10px; background:#fce7f3; color:#9d174d; padding:2px 6px; border-radius:4px;">Asynchronous</span>
        </div>
        <div class="node-desc">
          <b>1. Preprocessing:</b> OpenCV cv2 Grayscale, adaptive Gaussian thresholding.<br>
          <b>2. OCR Engine:</b> PyTesseract extracts raw multi-page handwritten/typed text.<br>
          <b>3. NLP Matching:</b> Levenshtein fuzzy distance matches medicine name, strength, dosage, duration against master catalog.<br>
          <b>4. Persistence:</b> Saved in <code>prescription_ocr_results</code> with confidence metrics.
        </div>
        <div class="node-code">ocr_engine.py • parse_prescription_text()</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 9: Pharmacist Review Desk -->
      <div class="node node-process">
        <div class="node-title">6. Pharmacist Side-by-Side Review Desk</div>
        <div class="node-desc">Pharmacist opens Online Orders portal. Modal renders high-res prescription image pages side-by-side with OCR extractions.</div>
        <div class="node-code">GET /api/prescriptions/:id/pages/:index • /ocr</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 10: Pharmacist Decision -->
      <div class="node node-decision">
        <div class="node-title">
          <span>Pharmacist Review Approval?</span>
          <span style="font-size:11px; font-weight:700;">One-Way Review Gate</span>
        </div>
        <div class="node-desc">Pharmacist inspects legality, dosage suitability, and doctor signature.</div>
      </div>

      <!-- Branching: Reject vs Approve -->
      <div style="display:grid; grid-template-columns: 1fr 1fr; gap:12px; margin-top:-6px;">
        <!-- Reject -->
        <div style="display:flex; flex-direction:column; align-items:center;">
          <span class="branch-label branch-no">REJECT RX</span>
          <div class="arrow-head" style="margin-bottom:6px;"></div>
          <div class="node node-end-error" style="width:100%;">
            <div class="node-title">Prescription Rejected</div>
            <div class="node-desc">Staff enters reason note. Order status set to <b>Rejected</b>. Customer notified. Stock released.</div>
            <div class="node-code">POST .../review-prescription {action: 'reject'}</div>
          </div>
        </div>

        <!-- Approve -->
        <div style="display:flex; flex-direction:column; align-items:center;">
          <span class="branch-label branch-yes">APPROVE RX</span>
          <div class="arrow-head" style="margin-bottom:6px;"></div>
          <div class="node node-process" style="width:100%;">
            <div class="node-title">Prescription Approved</div>
            <div class="node-desc">Status set to <b>Approved</b>. Order status transitions to <b>Processing</b>. Triggers FIFO batch allocation.</div>
            <div class="node-code">POST .../review-prescription {action: 'approve'}</div>
          </div>
        </div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 11: Packing & Out for Delivery -->
      <div class="node node-process">
        <div class="node-title">7. Packaging & Out for Delivery Dispatch</div>
        <div class="node-desc">Staff packs items from allocated batches. Status updated to <b>Out for Delivery</b>. Triggers automated OTP generation.</div>
        <div class="node-code">PUT /api/staff/online-orders/:id/status</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 12: OTP Generation -->
      <div class="node node-process" style="border-color:#a855f7;">
        <div class="node-title">8. Cryptographic 4-Digit OTP Generation</div>
        <div class="node-desc">Backend generates secure random 4-digit PIN via <code>secrets.randbelow(10000)</code>. Dispatched to customer via notification and timeline tracker.</div>
        <div class="node-code">order.delivery_otp = f"{secrets.randbelow(10000):04d}"</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 13: Delivery OTP Handshake -->
      <div class="node node-process">
        <div class="node-title">9. Delivery Handshake & PIN Entry</div>
        <div class="node-desc">Delivery personnel arrives at customer address. Customer provides 4-digit OTP. Personnel submits PIN into Online Orders portal.</div>
        <div class="node-code">PUT .../status {status: 'Delivered', otp: '1234'}</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 14: Decision OTP Valid -->
      <div class="node node-decision">
        <div class="node-title">
          <span>Entered PIN Matches delivery_otp?</span>
          <span style="font-size:11px; font-weight:700;">PIN Check</span>
        </div>
        <div class="node-desc">Backend compares submitted OTP with database hash/string for order.</div>
      </div>

      <!-- Branching: Valid vs Invalid OTP -->
      <div style="display:grid; grid-template-columns: 1fr 1fr; gap:12px; margin-top:-6px;">
        <!-- Invalid PIN -->
        <div style="display:flex; flex-direction:column; align-items:center;">
          <span class="branch-label branch-no">INVALID PIN</span>
          <div class="arrow-head" style="margin-bottom:6px;"></div>
          <div class="node node-process" style="width:100%; border-color:#f87171;">
            <div class="node-title">OTP Rejection Dialog</div>
            <div class="node-desc">Throws 400 <code>INVALID_OTP</code>. Displays Incorrect PIN Dialog with <i>Try Again</i> or <i>Regenerate OTP</i>. Status remains Out for Delivery.</div>
            <div class="node-code">raise ValidationError("Invalid delivery OTP")</div>
          </div>
        </div>

        <!-- Valid PIN -->
        <div style="display:flex; flex-direction:column; align-items:center;">
          <span class="branch-label branch-yes">VALID PIN</span>
          <div class="arrow-head" style="margin-bottom:6px;"></div>
          <div class="node node-end-success" style="width:100%;">
            <div class="node-title">Order Delivered & Paid</div>
            <div class="node-desc">Status set to <b>Delivered</b>. If COD, payment marked <b>PAID</b>. Update button hidden. Customer tracking updated.</div>
            <div class="node-code">status = 'Delivered', payment = 'PAID'</div>
          </div>
        </div>
      </div>

    </div>

    <!-- ==================== TRACK 3: POS CASHIER & REPLENISHMENT ==================== -->
    <div class="swimlane">
      <div class="lane-header">
        <div class="lane-title">
          <span style="color:#0d9488;">Track 3:</span> POS Sales & Inventory Replenishment
        </div>
        <div class="lane-subtitle">Walk-in retail checkout, atomic stock depletion, demand forecasting & reordering</div>
      </div>

      <!-- Node 15: Start Walk-in -->
      <div class="node node-start">
        <div class="node-title">WALK-IN CUSTOMER AT POS COUNTER</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 16: POS Cashier Terminal -->
      <div class="node node-process">
        <div class="node-title">10. High-Speed POS Billing Terminal</div>
        <div class="node-desc">Cashier scans barcode or searches medicines. Instant display of prices, active batches, and real-time available quantities.</div>
        <div class="node-code">POST /api/sales/ (SalesForm.jsx)</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 17: Payment & Invoice Generation -->
      <div class="node node-process">
        <div class="node-title">11. Atomic Sale & ReportLab PDF Invoice</div>
        <div class="node-desc">Payment collected (Cash/Card/UPI). System triggers FIFO batch allocation. Generates itemized GST Tax Invoice PDF via ReportLab.</div>
        <div class="node-code">GET /api/sales/invoice/:id (ReportLab Engine)</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <div class="node node-end-success">
        <div class="node-title">IN-STORE SALE COMPLETED</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 18: Stream Data to Replenishment -->
      <div class="node node-process" style="border-color:#14b8a6;">
        <div class="node-title">12. Sales Velocity Data Ingestion</div>
        <div class="node-desc">All POS sales items and online orders feed daily sales velocities into ReplenishmentService.</div>
        <div class="node-code">SaleItem.quantity + OrderItem.quantity (30d / 7d)</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 19: Demand Forecasting Calculation -->
      <div class="node node-ai">
        <div class="node-title">
          <span>Predictive Replenishment Forecasting</span>
          <span style="font-size:10px; background:#ccfbf1; color:#0f766e; padding:2px 6px; border-radius:4px;">Algorithms</span>
        </div>
        <div class="node-desc">
          <b>Velocity:</b> Computes moving averages <code>avg_daily_7d</code> vs <code>avg_daily_30d</code>.<br>
          <b>Trend:</b> Identifies INCREASING (&gt;1.2x), STABLE, or DECREASING (&lt;0.8x).<br>
          <b>Safety Stock:</b> <code>forecast_daily &times; 7 days</code>.<br>
          <b>Reorder Point:</b> <code>ROP = (forecast_daily &times; LeadTime) + SafetyStock</code>.<br>
          <b>Days to Stockout:</b> <code>current_stock / forecast_daily</code>.
        </div>
        <div class="node-code">ReplenishmentService.calculate_predictions()</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 20: Decision Reorder Point Reached -->
      <div class="node node-decision">
        <div class="node-title">
          <span>Projected Stock &lt;= Reorder Point (ROP)?</span>
          <span style="font-size:11px; font-weight:700;">Reorder Trigger</span>
        </div>
        <div class="node-desc">Evaluates if current stock + pending POs is insufficient to cover lead time demand.</div>
      </div>

      <!-- Branching: Priority Check -->
      <div style="display:grid; grid-template-columns: 1fr 1fr; gap:12px; margin-top:-6px;">
        <!-- No Action -->
        <div style="display:flex; flex-direction:column; align-items:center;">
          <span class="branch-label branch-no">NO (Healthy)</span>
          <div class="arrow-head" style="margin-bottom:6px;"></div>
          <div class="node node-process" style="width:100%;">
            <div class="node-title">Normal Stock Health</div>
            <div class="node-desc">No procurement required. Expiry engine continues multi-tier batch scanning (&lt;30d/60d).</div>
            <div class="node-code">priority = 'NORMAL' / 'NO ACTION'</div>
          </div>
        </div>

        <!-- Yes Reorder -->
        <div style="display:flex; flex-direction:column; align-items:center;">
          <span class="branch-label branch-yes">YES (Reorder)</span>
          <div class="arrow-head" style="margin-bottom:6px;"></div>
          <div class="node node-process" style="width:100%; border-color:#eab308;">
            <div class="node-title">1-Click Purchase Order</div>
            <div class="node-desc">Flags priority (CRITICAL/HIGH). Manager generates PO for supplier with recommended quantities.</div>
            <div class="node-code">POST /api/inventory/replenishment/orders</div>
          </div>
        </div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <!-- Node 21: Batch Restock Reception -->
      <div class="node node-process">
        <div class="node-title">13. Supplier Receiving & Batch Ingestion</div>
        <div class="node-desc">Supplier delivers physical stock. Staff marks purchase RECEIVED. System automatically creates new <code>medicine_batches</code> with batch_no, mfg_date, exp_date.</div>
        <div class="node-code">PUT /api/purchase/:id/status {status: 'RECEIVED'}</div>
      </div>

      <div class="arrow-down"><div class="arrow-line"></div><div class="arrow-head"></div></div>

      <div class="node node-end-success">
        <div class="node-title">INVENTORY RESTOCKED & READY</div>
      </div>

    </div>

    <!-- ==================== CENTRAL CONCURRENCY & FIFO BATCH ALLOCATION HUB ==================== -->
    <div class="sync-banner">
      <div style="display:flex; align-items:center; gap:16px;">
        <div style="background:#0d9488; color:white; width:44px; height:44px; border-radius:10px; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:20px;">
          &hArr;
        </div>
        <div>
          <div class="sync-title">PESSIMISTIC ROW-LOCKING & FIFO BATCH ALLOCATION HUB (Core Data Invariant Engine)</div>
          <div class="sync-desc">
            All Online Orders and POS Sales lock rows with <code>SELECT ... FOR UPDATE</code>. Stock is deducted strictly from earliest-expiring active batches (FIFO).<br>
            Guarantees total batch stock invariant: <code>sum(medicine_batches.quantity) == medicines.quantity</code> with zero overselling under concurrent load.
          </div>
        </div>
      </div>
      <div style="display:flex; gap:8px;">
        <span class="node-code" style="background:#ccfbf1; color:#0f766e; font-weight:700;">with_for_update()</span>
        <span class="node-code" style="background:#ccfbf1; color:#0f766e; font-weight:700;">order_batch_allocations</span>
        <span class="node-code" style="background:#ccfbf1; color:#0f766e; font-weight:700;">sale_batch_allocations</span>
      </div>
    </div>

  </div>

  <!-- Footer -->
  <div class="footer">
    <div>
      <b>Medi-Flow Systems Operational Workflow Specification v2.4</b> • Formally verified against 8-stage verification suite & 100-sale concurrency test
    </div>
    <div>
      BPMN / UML Standard Flow • High-Resolution Technical Documentation
    </div>
  </div>
</div>

</body>
</html>
"""

html_path = os.path.join(output_dir, "workflow_diagram.html")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_workflow)

print(f"Saved HTML workflow template: {html_path}")

# Render to PNG using Playwright
png_path = os.path.join(output_dir, "workflow_diagram.png")
with sync_playwright() as p:
    browser = p.chromium.launch()
    # 2600 x 3500 canvas with device_scale_factor=1.2 for crisp typography
    page = browser.new_page(viewport={"width": 2600, "height": 3500}, device_scale_factor=1.2)
    page.goto(f"file:///{html_path.replace(os.sep, '/')}")
    page.screenshot(path=png_path, full_page=True)
    browser.close()

print(f"Generated {png_path} - Size: {os.path.getsize(png_path)} bytes")
