from . import db
from datetime import datetime

class Order(db.Model):
    __tablename__ = 'orders'
    
    order_id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.customer_id'), nullable=False)
    order_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(50), nullable=False, default='Pending Review')
    # Status options: 'Pending Review', 'Approved', 'Processing', 'Out for Delivery', 'Delivered', 'Rejected', 'Cancelled'
    
    payment_method = db.Column(db.String(50), default='Cash on Delivery')
    payment_status = db.Column(db.String(20), nullable=False, default='PENDING')  # 'PENDING', 'PAID', 'FAILED'
    
    # Shipping Address
    shipping_address = db.Column(db.Text, nullable=False)
    shipping_city = db.Column(db.String(100))
    shipping_state = db.Column(db.String(100))
    shipping_pincode = db.Column(db.String(10))
    
    # Prescription (if needed)
    requires_prescription = db.Column(db.Boolean, default=False)
    prescription_uploaded = db.Column(db.Boolean, default=False)
    prescription_file_path = db.Column(db.Text)
    prescription_status = db.Column(db.String(50))  # 'Pending', 'Approved', 'Rejected'
    
    # Staff notes
    staff_notes = db.Column(db.Text)
    reviewed_by = db.Column(db.Integer)  # User ID who reviewed (optional)
    reviewed_at = db.Column(db.DateTime)
    
    # Timestamps
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Delivery OTP
    delivery_otp = db.Column(db.String(4))
    
    # Relationships
    order_items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')
    status_history = db.relationship('OrderStatusHistory', backref='order', lazy=True, cascade='all, delete-orphan')

    @property
    def prescription_file_paths(self):
        """Return list of all uploaded prescription paths/URLs"""
        if not self.prescription_file_path:
            return []
        import json
        try:
            val = json.loads(self.prescription_file_path)
            if isinstance(val, list):
                return val
        except Exception:
            pass
        return [self.prescription_file_path]
    
    def to_dict(self):
        return {
            'order_id': self.order_id,
            'customer_id': self.customer_id,
            'order_date': self.order_date.isoformat() if self.order_date else None,
            'total_amount': float(self.total_amount) if self.total_amount is not None else 0.0,
            'status': self.status,
            'payment_method': self.payment_method,
            'payment_status': self.payment_status,
            'shipping_address': self.shipping_address,
            'shipping_city': self.shipping_city,
            'shipping_state': self.shipping_state,
            'shipping_pincode': self.shipping_pincode,
            'requires_prescription': self.requires_prescription,
            'prescription_uploaded': self.prescription_uploaded,
            'prescription_status': self.prescription_status,
            'prescription_file_path': self.prescription_file_path,
            'prescription_file_paths': self.prescription_file_paths,
            'prescription_pages_count': len(self.prescription_file_paths),
            'staff_notes': self.staff_notes,
            'delivery_otp': self.delivery_otp,
            'item_count': len(self.order_items) if self.order_items else 0,
        }

    def __repr__(self):
        return f'<Order {self.order_id}>'

class OrderItem(db.Model):
    __tablename__ = 'order_items'
    
    order_item_id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
    medicine_id = db.Column(db.Integer, db.ForeignKey('medicines.medicine_id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    product_type = db.Column(db.String(10))  # 'OTC' or 'Rx' (snapshot at time of order)
    
    def to_dict(self):
        med = getattr(self, 'medicine', None)
        return {
            'order_item_id': self.order_item_id,
            'medicine_id': self.medicine_id,
            'medicine_name': med.name if med else f'Medicine #{self.medicine_id}',
            'company': med.company.name if med and med.company else 'N/A',
            'batch_no': med.batch_no if med else None,
            'quantity': self.quantity,
            'unit_price': float(self.unit_price) if self.unit_price is not None else 0.0,
            'subtotal': float(self.subtotal) if self.subtotal is not None else 0.0,
            'product_type': self.product_type
        }

    def __repr__(self):
        return f'<OrderItem {self.order_item_id}>'

class OrderStatusHistory(db.Model):
    __tablename__ = 'order_status_history'
    
    history_id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
    status = db.Column(db.String(50), nullable=False)
    changed_by = db.Column(db.Integer)  # User ID who changed status (optional)
    changed_at = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)
    
    def to_dict(self):
        from models.user import User
        reviewer = User.query.get(self.changed_by) if self.changed_by else None
        return {
            'status': self.status,
            'changed_at': self.changed_at.isoformat() if self.changed_at else None,
            'changed_by': reviewer.username if reviewer else 'System',
            'notes': self.notes
        }

    def __repr__(self):
        return f'<OrderStatusHistory {self.history_id}>'
