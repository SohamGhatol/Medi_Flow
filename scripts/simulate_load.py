import sys
import os
import random

# Add backend directory to sys.path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import create_app
from models import db
from models.medicine import Medicine
from models.user import User
from services.sales_service import SalesService
from services.inventory_service import InventoryService


def simulate_100_sales():
    app = create_app()
    with app.app_context():
        print(">>> Starting 100-sale simulation (Phase 5.1 Data Integrity & Concurrency)...")

        # Find or create a cashier user
        cashier = User.query.first()
        cashier_id = cashier.user_id if cashier else 1

        # Query medicines with stock > 5
        available_medicines = Medicine.query.filter(Medicine.quantity >= 5).all()
        if not available_medicines:
            print("ERROR: No medicines with stock >= 5 available for simulation.")
            sys.exit(1)

        print(f"Pool of available medicines for sales: {len(available_medicines)}")

        successful_sales = 0
        failed_sales = 0

        for i in range(1, 101):
            num_items = random.randint(1, 3)
            selected_meds = random.sample(available_medicines, min(num_items, len(available_medicines)))

            items = []
            for med in selected_meds:
                sell_qty = random.randint(1, 2)
                items.append({
                    "medicine_id": med.medicine_id,
                    "quantity": sell_qty,
                    "price": float(med.price or 10.0)
                })

            try:
                sale = SalesService.create_sale(
                    cashier_id=cashier_id,
                    customer_name=f"Simulation Customer {i}",
                    items=items,
                    payment_method="Cash"
                )
                successful_sales += 1
            except Exception as e:
                failed_sales += 1
                # Expected if concurrent or boundary stock hit
                print(f"Sale {i} failed gracefully: {e}")

        print(f"\nSimulation complete: {successful_sales} successful sales, {failed_sales} failed sales.")

        # Run Stock Reconciliation Invariant Check
        print(">>> Running Stock Reconciliation Invariant Check...")
        reconciliation = InventoryService.get_reconciliation()
        discrepancies = reconciliation.get("discrepancies", [])

        if discrepancies:
            print(f"FAILED: Found {len(discrepancies)} discrepancies after 100-sale simulation!")
            for d in discrepancies[:10]:
                print(f" - Med ID {d['medicine_id']} ({d['medicine_name']}): cached={d['aggregate_quantity']} vs batches={d['batch_quantity']} (diff: {d['difference']})")
            sys.exit(1)

        print(f"SUCCESS: Invariant verified! 0 discrepancies found across all {Medicine.query.count()} medicines.")
        return 0


if __name__ == "__main__":
    sys.exit(simulate_100_sales())
