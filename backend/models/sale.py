from . import db
from datetime import datetime


class Sale(db.Model):
    __tablename__ = 'sales'

    sale_id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=True)
    total = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    cashier_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=True)
    payment_method = db.Column(db.String(50), default='Cash')
    date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # DEPRECATED (expand phase): kept so legacy queries and existing DB rows work smoothly
    medicine_id = db.Column(db.Integer, db.ForeignKey('medicines.medicine_id'), nullable=True)
    quantity = db.Column(db.Integer, nullable=True)
    price = db.Column(db.Numeric(10, 2), nullable=True)

    # Relationships
    medicine = db.relationship('Medicine', backref='sales', lazy=True)
    cashier = db.relationship('User', backref='sales', lazy=True)
    items = db.relationship('SaleItem', backref='sale', cascade='all, delete-orphan', lazy=True)

    def to_dict(self):
        return {
            'sale_id': self.sale_id,
            'customer_name': self.customer_name,
            'total': float(self.total) if self.total is not None else 0.0,
            'cashier_id': self.cashier_id,
            'cashier_name': self.cashier.username if self.cashier else None,
            'payment_method': self.payment_method,
            'date': self.date.isoformat() if self.date else None,
            'items': [item.to_dict() for item in self.items] if self.items else [
                # Fallback representation for legacy single-item records
                {
                    'medicine_id': self.medicine_id,
                    'medicine_name': self.medicine.name if self.medicine else None,
                    'quantity': self.quantity,
                    'unit_price': float(self.price) if self.price is not None else 0.0,
                    'subtotal': float(self.total) if self.total is not None else 0.0,
                }
            ] if self.medicine_id else []
        }

    def __repr__(self):
        return f'<Sale {self.sale_id}>'


class SaleItem(db.Model):
    __tablename__ = 'sale_items'

    sale_item_id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey('sales.sale_id'), nullable=False)
    medicine_id = db.Column(db.Integer, db.ForeignKey('medicines.medicine_id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)

    # Relationships
    medicine = db.relationship('Medicine', lazy=True)

    def to_dict(self):
        return {
            'sale_item_id': self.sale_item_id,
            'sale_id': self.sale_id,
            'medicine_id': self.medicine_id,
            'medicine_name': self.medicine.name if self.medicine else None,
            'quantity': self.quantity,
            'unit_price': float(self.unit_price) if self.unit_price is not None else 0.0,
            'subtotal': float(self.subtotal) if self.subtotal is not None else 0.0,
        }

    def __repr__(self):
        return f'<SaleItem {self.sale_item_id} (Sale {self.sale_id})>'