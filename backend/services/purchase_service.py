from datetime import date, datetime

from constants import BatchStatus, PurchaseStatus
from errors import ConflictError, NotFoundError, ValidationError
from models import db
from models.batch import MedicineBatch
from models.medicine import Medicine
from models.purchase import Purchase


class PurchaseService:
    @staticmethod
    def _create_batch(purchase: Purchase, medicine: Medicine, batch_info: dict) -> MedicineBatch:
        exp_date = batch_info.get("exp_date") or medicine.exp_date
        if isinstance(exp_date, str):
            exp_date = datetime.strptime(exp_date, '%Y-%m-%d').date()
            
        mfg_date = batch_info.get("mfg_date")
        if isinstance(mfg_date, str):
            mfg_date = datetime.strptime(mfg_date, '%Y-%m-%d').date()

        status = BatchStatus.ACTIVE if exp_date else BatchStatus.UNKNOWN_EXPIRY
        if exp_date and exp_date < date.today():
            status = BatchStatus.EXPIRED

        batch = MedicineBatch(
            medicine_id=medicine.medicine_id,
            batch_no=batch_info.get("batch_no") or purchase.invoice_no or f"PUR-{purchase.purchase_id}",
            mfg_date=mfg_date,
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

    @classmethod
    def create_purchase(cls, data: dict) -> Purchase:
        required_fields = ['supplier_id', 'medicine_id', 'quantity', 'cost_price', 'invoice_no', 'batch_no', 'exp_date']
        for field in required_fields:
            if field not in data:
                raise ValidationError(f'Missing required field: {field}')

        medicine = Medicine.query.with_for_update().get(data['medicine_id'])
        if not medicine:
            raise NotFoundError('Medicine not found. Please create medicine first.')

        total = float(data['cost_price']) * int(data['quantity'])
        status = data.get('status', PurchaseStatus.RECEIVED)

        expected_date = None
        if data.get('expected_date'):
            expected_date = datetime.strptime(data['expected_date'], '%Y-%m-%d')

        mfg_date = None
        if data.get('mfg_date'):
            mfg_date = datetime.strptime(data['mfg_date'], '%Y-%m-%d').date()

        exp_date = datetime.strptime(data['exp_date'], '%Y-%m-%d').date()
        if exp_date < datetime.utcnow().date():
            raise ValidationError('Cannot receive expired batch stock!')

        if mfg_date and exp_date and mfg_date > exp_date:
            raise ValidationError('Manufacturing date cannot be after expiry date!')

        purchase = Purchase(
            supplier_id=data['supplier_id'],
            medicine_id=data['medicine_id'],
            quantity=int(data['quantity']),
            cost_price=data['cost_price'],
            total=total,
            invoice_no=data['invoice_no'],
            status=status,
            expected_date=expected_date
        )
        db.session.add(purchase)

        if status == PurchaseStatus.RECEIVED:
            existing_batch = MedicineBatch.query.filter_by(
                medicine_id=data['medicine_id'],
                batch_no=data['batch_no']
            ).first()
            if existing_batch:
                raise ValidationError(f"Batch number {data['batch_no']} already exists for this medicine.")

            new_batch = MedicineBatch(
                medicine_id=data['medicine_id'],
                batch_no=data['batch_no'],
                mfg_date=mfg_date,
                exp_date=exp_date,
                quantity=int(data['quantity']),
                status='ACTIVE'
            )
            db.session.add(new_batch)
            medicine.quantity = (medicine.quantity or 0) + int(data['quantity'])

        db.session.commit()
        return purchase

    @classmethod
    def list_purchases(cls, start_date=None, end_date=None, medicine_id=None) -> list[dict]:
        query = Purchase.query
        if start_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d')
                query = query.filter(Purchase.date >= start)
            except ValueError:
                pass

        if end_date:
            try:
                end = datetime.strptime(end_date, '%Y-%m-%d')
                query = query.filter(Purchase.date <= end)
            except ValueError:
                pass

        if medicine_id:
            query = query.filter(Purchase.medicine_id == medicine_id)

        purchases = query.order_by(Purchase.date.desc()).all()
        return [p.to_dict() for p in purchases]

    @classmethod
    def get_purchase(cls, purchase_id: int) -> dict:
        purchase = Purchase.query.get(purchase_id)
        if not purchase:
            raise NotFoundError("Purchase not found")
        return purchase.to_dict()
