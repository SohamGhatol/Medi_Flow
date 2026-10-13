from . import db
from datetime import datetime


class PurchaseStatus:
    PENDING = 'Pending'
    RECEIVED = 'Received'
    CANCELLED = 'Cancelled'


class Purchase(db.Model):
    __tablename__ = 'purchases'
    
    purchase_id = db.Column(db.Integer, primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.supplier_id'), nullable=False)
    medicine_id = db.Column(db.Integer, db.ForeignKey('medicines.medicine_id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    cost_price = db.Column(db.Numeric(10, 2), nullable=False)
    total = db.Column(db.Numeric(10, 2), nullable=False)
    invoice_no = db.Column(db.String(50), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(50), nullable=False, default='Received')  # 'Pending', 'Received', 'Cancelled'
    expected_date = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    supplier = db.relationship('Supplier', backref='purchases', lazy=True)
    medicine = db.relationship('Medicine', backref='purchases', lazy=True)

    def to_dict(self):
        return {
            'purchase_id': self.purchase_id,
            'supplier_id': self.supplier_id,
            'supplier_name': self.supplier.name if self.supplier else None,
            'medicine_id': self.medicine_id,
            'medicine_name': self.medicine.name if self.medicine else None,
            'quantity': self.quantity,
            'cost_price': float(self.cost_price),
            'total': float(self.total),
            'invoice_no': self.invoice_no,
            'date': self.date.isoformat() if self.date else None,
            'status': self.status,
            'expected_date': self.expected_date.isoformat() if self.expected_date else None
        }

    def __repr__(self):
        return f'<Purchase {self.purchase_id}>'