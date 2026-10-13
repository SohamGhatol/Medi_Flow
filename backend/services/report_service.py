from datetime import datetime, timedelta

from sqlalchemy import func

from models import db
from models.medicine import Company, Medicine
from models.order import Order, OrderItem
from models.purchase import Purchase
from models.sale import Sale, SaleItem


class ReportService:
    @staticmethod
    def get_dashboard_stats(days: int = 30) -> dict:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        total_medicines = Medicine.query.count()
        low_stock_count = Medicine.query.filter(Medicine.quantity <= Medicine.min_stock).count()
        expiring_soon_count = Medicine.query.filter(
            Medicine.exp_date <= (datetime.now().date() + timedelta(days=30))
        ).count()

        total_sales = db.session.query(func.sum(Sale.total)).filter(
            Sale.date.between(start_date, end_date)
        ).scalar() or 0

        total_purchases = db.session.query(func.sum(Purchase.total)).filter(
            Purchase.date.between(start_date, end_date)
        ).scalar() or 0

        return {
            'total_medicines': total_medicines,
            'low_stock_medicines': low_stock_count,
            'expiring_soon': expiring_soon_count,
            'sales_period_total': float(total_sales),
            'purchases_period_total': float(total_purchases)
        }

    @staticmethod
    def get_sales_summary(period: str = 'monthly', limit: int = 10) -> list[dict]:
        if period == 'daily':
            date_format = '%Y-%m-%d'
            sale_group_by = func.date_trunc('day', Sale.date)
            order_group_by = func.date_trunc('day', Order.order_date)
        elif period == 'weekly':
            date_format = 'Week %W, %Y'
            sale_group_by = func.date_trunc('week', Sale.date)
            order_group_by = func.date_trunc('week', Order.order_date)
        else:
            date_format = '%Y-%m'
            sale_group_by = func.date_trunc('month', Sale.date)
            order_group_by = func.date_trunc('month', Order.order_date)

        pos_sales = db.session.query(
            sale_group_by.label('period'),
            func.sum(Sale.total).label('total_sales'),
            func.count(Sale.sale_id).label('transaction_count')
        ).group_by(sale_group_by).order_by(sale_group_by.desc()).limit(limit).all()

        online_orders = db.session.query(
            order_group_by.label('period'),
            func.sum(Order.total_amount).label('total_sales'),
            func.count(Order.order_id).label('transaction_count')
        ).filter(Order.status.not_in(['Cancelled', 'Rejected']))\
         .group_by(order_group_by).order_by(order_group_by.desc()).limit(limit).all()

        merged_data = {}
        for row in pos_sales:
            if not row.period:
                continue
            p_str = row.period.strftime(date_format)
            merged_data[p_str] = {
                'period': p_str,
                'total_sales': float(row.total_sales or 0),
                'transaction_count': int(row.transaction_count or 0),
                'pos_sales': float(row.total_sales or 0),
                'online_sales': 0.0
            }

        for row in online_orders:
            if not row.period:
                continue
            p_str = row.period.strftime(date_format)
            if p_str in merged_data:
                merged_data[p_str]['total_sales'] += float(row.total_sales or 0)
                merged_data[p_str]['transaction_count'] += int(row.transaction_count or 0)
                merged_data[p_str]['online_sales'] = float(row.total_sales or 0)
            else:
                merged_data[p_str] = {
                    'period': p_str,
                    'total_sales': float(row.total_sales or 0),
                    'transaction_count': int(row.transaction_count or 0),
                    'pos_sales': 0.0,
                    'online_sales': float(row.total_sales or 0)
                }

        result = list(merged_data.values())
        result.sort(key=lambda x: x['period'], reverse=True)
        return result[:limit]

    @staticmethod
    def get_top_medicines(limit: int = 10) -> list[dict]:
        pos_meds = db.session.query(
            Medicine.medicine_id,
            Medicine.name,
            Company.name.label('company'),
            func.sum(SaleItem.quantity).label('total_quantity'),
            func.sum(SaleItem.subtotal).label('total_revenue')
        ).join(SaleItem, Medicine.medicine_id == SaleItem.medicine_id)\
         .join(Company, Medicine.company_id == Company.company_id)\
         .group_by(Medicine.medicine_id, Medicine.name, Company.name).all()

        online_meds = db.session.query(
            Medicine.medicine_id,
            Medicine.name,
            Company.name.label('company'),
            func.sum(OrderItem.quantity).label('total_quantity'),
            func.sum(OrderItem.subtotal).label('total_revenue')
        ).join(OrderItem, Medicine.medicine_id == OrderItem.medicine_id)\
         .join(Order, OrderItem.order_id == Order.order_id)\
         .join(Company, Medicine.company_id == Company.company_id)\
         .filter(Order.status.not_in(['Cancelled', 'Rejected']))\
         .group_by(Medicine.medicine_id, Medicine.name, Company.name).all()

        merged = {}
        for row in pos_meds:
            merged[row.medicine_id] = {
                'medicine_id': row.medicine_id,
                'name': row.name,
                'company': row.company,
                'total_quantity': int(row.total_quantity or 0),
                'total_revenue': float(row.total_revenue or 0)
            }

        for row in online_meds:
            if row.medicine_id in merged:
                merged[row.medicine_id]['total_quantity'] += int(row.total_quantity or 0)
                merged[row.medicine_id]['total_revenue'] += float(row.total_revenue or 0)
            else:
                merged[row.medicine_id] = {
                    'medicine_id': row.medicine_id,
                    'name': row.name,
                    'company': row.company,
                    'total_quantity': int(row.total_quantity or 0),
                    'total_revenue': float(row.total_revenue or 0)
                }

        sorted_meds = sorted(merged.values(), key=lambda x: x['total_quantity'], reverse=True)
        return sorted_meds[:limit]

    @staticmethod
    def get_expiry_list(days: int = 90) -> list[dict]:
        threshold_date = datetime.now().date() + timedelta(days=days)
        expiring_meds = Medicine.query.filter(
            Medicine.exp_date <= threshold_date
        ).order_by(Medicine.exp_date.asc()).all()

        result = []
        today = datetime.now().date()
        for med in expiring_meds:
            days_to_expiry = (med.exp_date - today).days if med.exp_date else None
            result.append({
                'medicine_id': med.medicine_id,
                'name': med.name,
                'company': med.company.name if med.company else 'N/A',
                'batch_no': med.batch_no,
                'exp_date': med.exp_date.isoformat() if med.exp_date else None,
                'days_to_expiry': days_to_expiry,
                'quantity': med.quantity
            })
        return result

    @staticmethod
    def export_table_csv(table: str) -> str:
        import io

        import pandas as pd

        from errors import ValidationError

        table_map = {
            'medicines': Medicine,
            'sales': Sale,
            'purchases': Purchase
        }

        if table not in table_map:
            raise ValidationError('Invalid table name')

        model = table_map[table]
        records = model.query.all()

        data = []
        if table == 'medicines':
            for record in records:
                data.append({
                    'medicine_id': record.medicine_id,
                    'name': record.name,
                    'company_id': record.company_id,
                    'batch_no': record.batch_no,
                    'mfg_date': record.mfg_date.isoformat() if record.mfg_date else None,
                    'exp_date': record.exp_date.isoformat() if record.exp_date else None,
                    'quantity': record.quantity,
                    'min_stock': record.min_stock,
                    'price': float(record.price or 0)
                })
        elif table == 'sales':
            for record in records:
                data.append({
                    'sale_id': record.sale_id,
                    'medicine_id': record.medicine_id,
                    'quantity': record.quantity,
                    'price': float(record.price or 0),
                    'total': float(record.total or 0),
                    'customer_name': record.customer_name,
                    'date': record.date.isoformat() if record.date else None
                })
        elif table == 'purchases':
            for record in records:
                data.append({
                    'purchase_id': record.purchase_id,
                    'supplier_id': record.supplier_id,
                    'medicine_id': record.medicine_id,
                    'quantity': record.quantity,
                    'cost_price': float(record.cost_price or 0),
                    'total': float(record.total or 0),
                    'invoice_no': record.invoice_no,
                    'date': record.date.isoformat() if record.date else None
                })

        df = pd.DataFrame(data)
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False)
        csv_data = csv_buffer.getvalue()
        csv_buffer.close()
        return csv_data

