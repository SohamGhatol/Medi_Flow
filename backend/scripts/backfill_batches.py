import sys
import os

# Add parent directory to path so models and config can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from models import db
from models.medicine import Medicine
from models.batch import MedicineBatch
from constants import BatchStatus


def backfill_batches(dry_run=True):
    app = create_app()
    with app.app_context():
        medicines = Medicine.query.all()
        created_count = 0
        total_qty_backfilled = 0

        print(f"Scanning {len(medicines)} medicines (dry_run={dry_run})...")
        for med in medicines:
            # Active/unexpired batches sum
            batches = MedicineBatch.query.filter_by(medicine_id=med.medicine_id).all()
            batch_qty = sum(b.quantity for b in batches if b.status in (BatchStatus.ACTIVE, BatchStatus.UNKNOWN_EXPIRY))

            med_qty = med.quantity or 0
            if med_qty > batch_qty:
                deficit = med_qty - batch_qty
                print(f"Medicine '{med.name}' (ID {med.medicine_id}): catalog qty={med_qty}, batch sum={batch_qty}. Deficit: {deficit}")
                if not dry_run:
                    new_batch = MedicineBatch(
                        medicine_id=med.medicine_id,
                        batch_no=f"BF-{med.medicine_id}-{med.batch_no or 'GEN'}",
                        exp_date=med.exp_date,
                        quantity=deficit,
                        status=BatchStatus.ACTIVE if med.exp_date else BatchStatus.UNKNOWN_EXPIRY
                    )
                    db.session.add(new_batch)
                created_count += 1
                total_qty_backfilled += deficit

        if not dry_run:
            db.session.commit()
            print(f"Committed {created_count} batches, totaling {total_qty_backfilled} units.")
        else:
            print(f"Dry run complete. Would create {created_count} batches, totaling {total_qty_backfilled} units.")


if __name__ == "__main__":
    is_dry = "--apply" not in sys.argv
    backfill_batches(dry_run=is_dry)
