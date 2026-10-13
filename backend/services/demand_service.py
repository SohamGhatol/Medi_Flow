from datetime import datetime, timedelta

from sqlalchemy import Date, func

from errors import ValidationError
from models import db
from models.medicine import Medicine
from models.order import Order, OrderItem
from models.sale import Sale, SaleItem


class DemandService:
    @staticmethod
    def get_demand_data(start_date, end_date, medicine_id=None):
        sales_q = db.session.query(
            SaleItem.medicine_id.label('medicine_id'),
            SaleItem.quantity.label('quantity'),
            Sale.date.label('txn_date')
        ).join(Sale, SaleItem.sale_id == Sale.sale_id).filter(Sale.date.between(start_date, end_date))

        if medicine_id:
            sales_q = sales_q.filter(SaleItem.medicine_id == medicine_id)

        valid_statuses = ['Approved', 'Processing', 'Out for Delivery', 'Delivered']
        orders_q = db.session.query(
            OrderItem.medicine_id.label('medicine_id'),
            OrderItem.quantity.label('quantity'),
            Order.order_date.label('txn_date')
        ).join(Order, Order.order_id == OrderItem.order_id).filter(
            Order.order_date.between(start_date, end_date),
            Order.status.in_(valid_statuses)
        )

        if medicine_id:
            orders_q = orders_q.filter(OrderItem.medicine_id == medicine_id)

        return sales_q.union_all(orders_q).subquery()

    @classmethod
    def get_heatmap(cls, days_param: int = 30, granularity: str = 'day', medicine_id: int | None = None) -> dict:
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days_param)

        txns = cls.get_demand_data(start_date, end_date, medicine_id)

        results = []
        if granularity == 'day':
            query = db.session.query(
                txns.c.medicine_id,
                Medicine.name.label('medicine_name'),
                func.extract('isodow', txns.c.txn_date).label('day_of_week'),
                func.sum(txns.c.quantity).label('total_qty')
            ).join(Medicine, Medicine.medicine_id == txns.c.medicine_id)\
             .group_by(txns.c.medicine_id, Medicine.name, func.extract('isodow', txns.c.txn_date))

            rows = query.all()
            med_map = {}
            for r in rows:
                m_id = r.medicine_id
                if m_id not in med_map:
                    med_map[m_id] = {
                        'medicine_id': m_id,
                        'medicine_name': r.medicine_name,
                        '1': 0, '2': 0, '3': 0, '4': 0, '5': 0, '6': 0, '7': 0,
                        'total': 0
                    }
                day_str = str(int(r.day_of_week))
                qty = int(r.total_qty)
                med_map[m_id][day_str] = qty
                med_map[m_id]['total'] += qty

            results = list(med_map.values())
            results.sort(key=lambda x: x['total'], reverse=True)

        elif granularity == 'hour':
            query = db.session.query(
                txns.c.medicine_id,
                Medicine.name.label('medicine_name'),
                func.extract('hour', txns.c.txn_date).label('hour_of_day'),
                func.sum(txns.c.quantity).label('total_qty')
            ).join(Medicine, Medicine.medicine_id == txns.c.medicine_id)\
             .group_by(txns.c.medicine_id, Medicine.name, func.extract('hour', txns.c.txn_date))

            rows = query.all()
            med_map = {}
            for r in rows:
                m_id = r.medicine_id
                if m_id not in med_map:
                    med_map[m_id] = {
                        'medicine_id': m_id,
                        'medicine_name': r.medicine_name,
                        'total': 0
                    }
                    for h in range(24):
                        med_map[m_id][str(h)] = 0

                hour_str = str(int(r.hour_of_day))
                qty = int(r.total_qty)
                med_map[m_id][hour_str] = qty
                med_map[m_id]['total'] += qty

            results = list(med_map.values())
            results.sort(key=lambda x: x['total'], reverse=True)

        weeks = max(1, days_param / 7.0)
        return {
            'granularity': granularity,
            'days_period': days_param,
            'weeks': weeks,
            'data': results
        }

    @classmethod
    def get_trend(cls, days_param: int = 30, medicine_id: int | None = None) -> dict:
        if not medicine_id:
            raise ValidationError('medicine_id is required for trend')

        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days_param)

        txns = cls.get_demand_data(start_date, end_date, medicine_id)

        query = db.session.query(
            func.cast(txns.c.txn_date, Date).label('day'),
            func.sum(txns.c.quantity).label('total_qty')
        ).group_by(func.cast(txns.c.txn_date, Date))\
         .order_by(func.cast(txns.c.txn_date, Date))

        rows = query.all()

        date_list = [start_date.date() + timedelta(days=x) for x in range((end_date.date() - start_date.date()).days + 1)]
        trend_dict = {d.isoformat(): 0 for d in date_list}

        for r in rows:
            d_str = r.day.isoformat() if hasattr(r.day, 'isoformat') else str(r.day)
            if d_str in trend_dict:
                trend_dict[d_str] = int(r.total_qty)

        trend_data = []
        values = list(trend_dict.values())

        for i, (date_str, val) in enumerate(trend_dict.items()):
            start_idx = max(0, i - 6)
            window = values[start_idx:i+1]
            avg = sum(window) / len(window) if window else 0

            is_spike = False
            if len(window) >= 3 and val > (avg * 1.5) and val > (avg + 5):
                is_spike = True

            trend_data.append({
                'date': date_str,
                'actual': val,
                'moving_avg': round(avg, 2),
                'is_spike': is_spike
            })

        return {
            'medicine_id': medicine_id,
            'trend': trend_data
        }

    @classmethod
    def get_ranking(cls, days_param: int = 30) -> list[dict]:
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days_param)

        txns = cls.get_demand_data(start_date, end_date)

        query = db.session.query(
            txns.c.medicine_id,
            Medicine.name.label('medicine_name'),
            Medicine.quantity.label('current_stock'),
            func.sum(txns.c.quantity).label('total_qty')
        ).join(Medicine, Medicine.medicine_id == txns.c.medicine_id)\
         .group_by(txns.c.medicine_id, Medicine.name, Medicine.quantity)\
         .order_by(func.sum(txns.c.quantity).desc())\
         .limit(10)

        rows = query.all()

        results = []
        for r in rows:
            daily_avg = int(r.total_qty) / max(1, days_param)
            days_of_stock = int(r.current_stock) / daily_avg if daily_avg > 0 else 999

            results.append({
                'medicine_id': r.medicine_id,
                'medicine_name': r.medicine_name,
                'total_sold': int(r.total_qty),
                'daily_avg': round(daily_avg, 2),
                'current_stock': int(r.current_stock),
                'est_days_stock': round(days_of_stock, 1)
            })

        return results
