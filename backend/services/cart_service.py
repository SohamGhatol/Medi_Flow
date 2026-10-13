from datetime import datetime

from errors import NotFoundError, ValidationError
from models import db
from models.customer import CartItem
from models.medicine import Medicine


class CartService:
    @staticmethod
    def get_cart(customer_id: int) -> dict:
        cart_items = CartItem.query.filter_by(customer_id=customer_id).all()
        result = []
        total = 0.0
        has_rx_items = False
        today = datetime.now().date()

        for item in cart_items:
            medicine = item.medicine
            if not medicine:
                continue

            is_available = (
                medicine.quantity >= item.quantity and
                (medicine.exp_date is None or medicine.exp_date > today)
            )

            subtotal = float(medicine.price or 0) * item.quantity
            total += subtotal

            if medicine.product_type == 'Rx':
                has_rx_items = True

            result.append({
                'cart_item_id': item.cart_item_id,
                'medicine_id': medicine.medicine_id,
                'name': medicine.name,
                'company': medicine.company.name if medicine.company else 'N/A',
                'price': float(medicine.price or 0),
                'quantity': item.quantity,
                'subtotal': round(subtotal, 2),
                'product_type': medicine.product_type,
                'requires_prescription': medicine.product_type == 'Rx',
                'image_url': medicine.image_url or '/static/images/medicine-placeholder.png',
                'in_stock': is_available,
                'available_quantity': medicine.quantity,
                'added_at': item.added_at.isoformat() if item.added_at else None
            })

        return {
            'cart_items': result,
            'total': round(total, 2),
            'item_count': len(result),
            'requires_prescription': has_rx_items
        }

    @staticmethod
    def add_to_cart(customer_id: int, medicine_id: int, quantity: int) -> tuple[int, bool]:
        """Returns (cart_item_id, is_new)"""
        if quantity <= 0:
            raise ValidationError("Quantity must be greater than 0")

        medicine = Medicine.query.get(medicine_id)
        if not medicine:
            raise NotFoundError("Medicine not found")

        today = datetime.now().date()
        if medicine.exp_date and medicine.exp_date <= today:
            raise ValidationError("Medicine has expired")

        existing_item = CartItem.query.filter_by(
            customer_id=customer_id,
            medicine_id=medicine_id
        ).first()

        if existing_item:
            new_quantity = existing_item.quantity + quantity
            if medicine.quantity < new_quantity:
                raise ValidationError(f"Only {medicine.quantity} units available")
            existing_item.quantity = new_quantity
            db.session.commit()
            return existing_item.cart_item_id, False
        else:
            if medicine.quantity < quantity:
                raise ValidationError(f"Only {medicine.quantity} units available")
            new_item = CartItem(
                customer_id=customer_id,
                medicine_id=medicine_id,
                quantity=quantity
            )
            db.session.add(new_item)
            db.session.commit()
            return new_item.cart_item_id, True

    @staticmethod
    def update_cart_item(customer_id: int, cart_item_id: int, quantity: int) -> int:
        if quantity <= 0:
            raise ValidationError("Quantity must be greater than 0")

        cart_item = CartItem.query.filter_by(
            cart_item_id=cart_item_id,
            customer_id=customer_id
        ).first()
        if not cart_item:
            raise NotFoundError("Cart item not found")

        medicine = cart_item.medicine
        if medicine and medicine.quantity < quantity:
            raise ValidationError(f"Only {medicine.quantity} units available")

        cart_item.quantity = quantity
        db.session.commit()
        return cart_item.quantity

    @staticmethod
    def remove_from_cart(customer_id: int, cart_item_id: int) -> None:
        cart_item = CartItem.query.filter_by(
            cart_item_id=cart_item_id,
            customer_id=customer_id
        ).first()
        if not cart_item:
            raise NotFoundError("Cart item not found")

        db.session.delete(cart_item)
        db.session.commit()

    @staticmethod
    def clear_cart(customer_id: int) -> None:
        CartItem.query.filter_by(customer_id=customer_id).delete()
        db.session.commit()

    @staticmethod
    def get_cart_count(customer_id: int) -> int:
        return CartItem.query.filter_by(customer_id=customer_id).count()
