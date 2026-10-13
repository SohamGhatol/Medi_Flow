from datetime import datetime
from decimal import Decimal

from errors import NotFoundError, ValidationError
from models import db
from models.medicine import Medicine
from models.sale import Sale, SaleItem
from services.inventory_service import InventoryService


class SalesService:
    @staticmethod
    def create_sale(cashier_id: int, customer_name: str | None, items: list[dict], payment_method: str = "Cash") -> Sale:
        """
        Creates a new sale with one or more items and allocates inventory via FEFO.
        Accepts cashier_id, customer_name, items list, and optional payment_method.
        Items list format: [{'medicine_id': int, 'quantity': int, 'price': optional float/Decimal}]
        """
        if not items:
            raise ValidationError("A sale needs at least one item")

        # Create Sale header
        sale = Sale(
            customer_name=customer_name,
            cashier_id=cashier_id,
            payment_method=payment_method or "Cash",
            total=Decimal("0")
        )
        db.session.add(sale)
        db.session.flush()

        total = Decimal("0")
        created_items = []

        try:
            for raw in items:
                med_id = raw.get("medicine_id")
                if not med_id:
                    raise ValidationError("medicine_id is required for each item")

                medicine = Medicine.query.get(med_id)
                if not medicine:
                    raise NotFoundError(f"Medicine {med_id} not found")

                try:
                    qty = int(raw.get("quantity", 0))
                except (ValueError, TypeError):
                    raise ValidationError("Invalid quantity", details={"medicine_id": med_id})

                if qty <= 0:
                    raise ValidationError("Quantity must be positive", details={"medicine_id": medicine.medicine_id})

                unit_price = Decimal(str(raw.get("price"))) if raw.get("price") is not None else Decimal(str(medicine.price or 0))
                subtotal = unit_price * qty

                item = SaleItem(
                    sale_id=sale.sale_id,
                    medicine_id=medicine.medicine_id,
                    quantity=qty,
                    unit_price=unit_price,
                    subtotal=subtotal
                )
                db.session.add(item)
                db.session.flush()

                # Allocate stock via FEFO
                InventoryService.allocate_stock_fefo(
                    medicine_id=medicine.medicine_id,
                    requested_qty=qty,
                    allocation_type='sale',
                    reference_id=sale.sale_id,
                    sale_item=item
                )

                total += subtotal
                created_items.append(item)

            # Expand phase backwards compatibility: if exactly one item, populate legacy columns on Sale
            if len(created_items) == 1:
                sale.medicine_id = created_items[0].medicine_id
                sale.quantity = created_items[0].quantity
                sale.price = created_items[0].unit_price

            sale.total = total
            db.session.commit()
            return sale
        except Exception:
            db.session.rollback()
            raise

    @staticmethod
    def _format_sale_dict(sale: Sale) -> dict:
        first_item = sale.items[0] if sale.items else None
        return {
            'sale_id': sale.sale_id,
            'medicine_id': sale.medicine_id or (first_item.medicine_id if first_item else None),
            'medicine_name': (sale.medicine.name if sale.medicine else None) or (first_item.medicine.name if first_item and first_item.medicine else "Multiple Items"),
            'quantity': sale.quantity or (sum(i.quantity for i in sale.items) if sale.items else 0),
            'price': float(sale.price) if sale.price is not None else (float(first_item.unit_price) if first_item else 0.0),
            'total': float(sale.total) if sale.total is not None else 0.0,
            'customer_name': sale.customer_name,
            'date': sale.date.isoformat() if sale.date else None,
            'type': 'In-Store POS',
            'items': [item.to_dict() for item in sale.items] if sale.items else []
        }

    @classmethod
    def list_sales(cls, start_date: str | None = None, end_date: str | None = None, medicine_id: str | None = None) -> list[dict]:
        sale_query = Sale.query

        if start_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d')
                sale_query = sale_query.filter(Sale.date >= start)
            except ValueError:
                pass

        if end_date:
            try:
                end = datetime.strptime(end_date, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
                sale_query = sale_query.filter(Sale.date <= end)
            except ValueError:
                pass

        if medicine_id:
            sale_query = sale_query.filter(
                (Sale.medicine_id == medicine_id) |
                Sale.items.any(SaleItem.medicine_id == medicine_id)
            )

        sales = sale_query.order_by(Sale.date.desc()).all()
        return [cls._format_sale_dict(s) for s in sales]

    @classmethod
    def get_sale(cls, sale_id: int) -> dict:
        sale = cls.get_sale_model(sale_id)
        return cls._format_sale_dict(sale)

    @classmethod
    def get_sale_model(cls, sale_id: int) -> Sale:
        sale = Sale.query.get(sale_id)
        if not sale:
            raise NotFoundError('Sale not found')
        return sale


