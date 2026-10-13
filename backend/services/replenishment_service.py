from datetime import datetime, timedelta

from sqlalchemy import func

from constants import PurchaseStatus
from errors import ValidationError
from models import db
from models.medicine import Company, Medicine
from models.order import Order, OrderItem
from models.purchase import Purchase
from models.sale import Sale, SaleItem
from models.supplier import Supplier


class ReplenishmentService:
    @staticmethod
    def calculate_predictions() -> list[dict]:
        now = datetime.utcnow()
        thirty_days_ago = now - timedelta(days=30)
        seven_days_ago = now - timedelta(days=7)

        medicines = Medicine.query.join(Company).all()
        predictions = []

        for medicine in medicines:
            med_id = medicine.medicine_id

            # POS Sales via SaleItem
            pos_sales_30d = db.session.query(func.sum(SaleItem.quantity))\
                .join(Sale, SaleItem.sale_id == Sale.sale_id)\
                .filter(
                    SaleItem.medicine_id == med_id,
                    Sale.date >= thirty_days_ago
                ).scalar() or 0

            pos_sales_7d = db.session.query(func.sum(SaleItem.quantity))\
                .join(Sale, SaleItem.sale_id == Sale.sale_id)\
                .filter(
                    SaleItem.medicine_id == med_id,
                    Sale.date >= seven_days_ago
                ).scalar() or 0

            # Online Orders (Processing, Out for Delivery, Delivered)
            valid_statuses = ['Processing', 'Out for Delivery', 'Delivered']
            online_sales_30d = db.session.query(func.sum(OrderItem.quantity))\
                .join(Order)\
                .filter(
                    OrderItem.medicine_id == med_id,
                    Order.status.in_(valid_statuses),
                    Order.order_date >= thirty_days_ago
                ).scalar() or 0

            online_sales_7d = db.session.query(func.sum(OrderItem.quantity))\
                .join(Order)\
                .filter(
                    OrderItem.medicine_id == med_id,
                    Order.status.in_(valid_statuses),
                    Order.order_date >= seven_days_ago
                ).scalar() or 0

            total_30d = pos_sales_30d + online_sales_30d
            total_7d = pos_sales_7d + online_sales_7d

            avg_daily_30d = total_30d / 30.0
            avg_daily_7d = total_7d / 7.0

            trend = "STABLE"
            if total_30d == 0 and total_7d == 0:
                trend = "INSUFFICIENT DATA"
            elif avg_daily_7d > (avg_daily_30d * 1.2):
                trend = "INCREASING"
            elif avg_daily_7d < (avg_daily_30d * 0.8):
                trend = "DECREASING"

            forecast_daily = max(avg_daily_30d, avg_daily_7d)
            current_stock = medicine.quantity

            pending_purchases = db.session.query(func.sum(Purchase.quantity)).filter(
                Purchase.medicine_id == med_id,
                Purchase.status == PurchaseStatus.PENDING
            ).scalar() or 0

            days_until_stockout = None
            if forecast_daily > 0:
                days_until_stockout = int(current_stock / forecast_daily)

            # Lead time: check supplier lead_time_days or fallback to company
            supplier = Supplier.query.get(medicine.company_id)
            lead_time_days = supplier.lead_time_days if (supplier and supplier.lead_time_days) else (medicine.company.lead_time_days or 5)

            safety_stock = int(forecast_daily * 7)
            reorder_point = int(forecast_daily * lead_time_days) + safety_stock
            target_stock = int(forecast_daily * 30) + safety_stock
            recommended_quantity = max(0, target_stock - current_stock - pending_purchases)

            priority = "NO ACTION"
            if trend == "INSUFFICIENT DATA":
                priority = "INSUFFICIENT DATA"
            elif forecast_daily == 0:
                priority = "LOW"
            else:
                total_projected_stock = current_stock + pending_purchases
                if days_until_stockout is not None and days_until_stockout <= lead_time_days:
                    priority = "CRITICAL"
                elif total_projected_stock <= reorder_point:
                    priority = "HIGH"
                elif trend == "INCREASING":
                    priority = "MEDIUM"
                else:
                    priority = "NORMAL"

            predictions.append({
                'medicine_id': medicine.medicine_id,
                'medicine_name': medicine.name,
                'company_name': medicine.company.name,
                'supplier_id': medicine.company.company_id,
                'cost_price': float(medicine.price or 0) * 0.7,
                'current_stock': current_stock,
                'pending_purchases': pending_purchases,
                'demand_30d': total_30d,
                'demand_7d': total_7d,
                'forecast_daily': round(forecast_daily, 2),
                'trend': trend,
                'days_until_stockout': days_until_stockout,
                'lead_time_days': lead_time_days,
                'safety_stock': safety_stock,
                'reorder_point': reorder_point,
                'recommended_quantity': recommended_quantity,
                'priority': priority
            })

        return predictions

    @staticmethod
    def create_purchase_orders(suggestions: list[dict]) -> list[Purchase]:
        created_purchases = []
        for s in suggestions:
            try:
                qty = int(s.get("quantity") if s.get("quantity") is not None else s.get("order_qty", 0))
            except (ValueError, TypeError):
                raise ValidationError("Invalid order quantity", details={"medicine_id": s.get("medicine_id")})

            if qty <= 0:
                raise ValidationError("Order quantity must be positive", details={"medicine_id": s.get("medicine_id")})

            cost_price = float(s.get("cost_price") if s.get("cost_price") is not None else s.get("unit_cost", 0))
            invoice_no = f"REP-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{s.get('medicine_id')}"
            purchase = Purchase(
                supplier_id=s["supplier_id"],
                medicine_id=s["medicine_id"],
                quantity=qty,
                cost_price=cost_price,
                total=qty * cost_price,
                invoice_no=invoice_no,
                status=PurchaseStatus.PENDING,
            )
            db.session.add(purchase)
            created_purchases.append(purchase)

        db.session.commit()
        return created_purchases
