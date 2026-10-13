from datetime import datetime, timedelta

from errors import InsufficientStockError
from models import db
from models.batch import MedicineBatch, OrderBatchAllocation, SaleBatchAllocation
from models.medicine import Medicine


class InventoryService:
    @staticmethod
    def allocate_stock_fefo(medicine_id, requested_qty, allocation_type='sale', reference_id=None, sale_item=None):
        """
        Allocates stock from batches using FEFO (First-Expire-First-Out).
        Uses row-level locking to prevent race conditions.
        
        Args:
            medicine_id (int): ID of the medicine
            requested_qty (int): Quantity to allocate
            allocation_type (str): 'sale' or 'order'
            reference_id (int): sale_id or order_item_id
            
        Returns:
            list: List of created allocations
            
        Raises:
            InsufficientStockError: If not enough stock available
        """
        if requested_qty <= 0:
            return []
            
        try:
            # 1. Lock the parent medicine record to prevent concurrent updates to its aggregate quantity
            medicine = Medicine.query.with_for_update().get(medicine_id)
            if not medicine:
                raise ValueError(f"Medicine {medicine_id} not found")
                
            # 2. Lock and fetch eligible batches, ordered by exp_date
            # We skip EXPIRED or DEPLETED batches.
            # Use with_for_update() to lock these rows.
            batches = MedicineBatch.query.with_for_update().filter(
                MedicineBatch.medicine_id == medicine_id,
                MedicineBatch.quantity > 0,
                MedicineBatch.status.in_(['ACTIVE', 'UNKNOWN_EXPIRY'])
            ).order_by(MedicineBatch.exp_date.asc()).all()
            
            # Check if total available across valid batches is sufficient
            total_available = sum(b.quantity for b in batches)
            if total_available < requested_qty:
                raise InsufficientStockError(f"Insufficient stock for medicine {medicine_id}. Requested: {requested_qty}, Available: {total_available}")
                
            allocations = []
            remaining_qty = requested_qty
            
            # 3. Perform FEFO allocation
            for batch in batches:
                if remaining_qty <= 0:
                    break
                    
                alloc_qty = min(remaining_qty, batch.quantity)
                batch.quantity -= alloc_qty
                remaining_qty -= alloc_qty
                
                if batch.quantity == 0:
                    batch.status = 'DEPLETED'
                    
                # Create allocation record
                if allocation_type == 'sale':
                    alloc = SaleBatchAllocation(
                        sale_id=reference_id if reference_id is not None else (sale_item.sale_id if sale_item else None),
                        sale_item_id=sale_item.sale_item_id if sale_item else None,
                        batch_id=batch.batch_id,
                        quantity=alloc_qty
                    )
                elif allocation_type == 'order':
                    alloc = OrderBatchAllocation(
                        order_item_id=reference_id,
                        batch_id=batch.batch_id,
                        quantity=alloc_qty
                    )
                else:
                    raise ValueError(f"Invalid allocation type {allocation_type}")
                    
                db.session.add(alloc)
                allocations.append(alloc)
                
            # 4. Update the aggregate Medicine quantity cache
            medicine.quantity -= requested_qty
            
            # Note: We do NOT commit here. The caller should commit the entire transaction.
            return allocations
            
        except Exception as e:
            # The caller will handle the rollback
            raise e

    @staticmethod
    def get_expiry_risk(batch):
        """
        Analyzes a single MedicineBatch to determine expiry risk.
        Returns a dict with risk intelligence.
        """
        now = datetime.utcnow().date()
        
        # Default for unknown expiry
        if batch.status == 'UNKNOWN_EXPIRY' or not batch.exp_date:
            return {
                "days_remaining": None,
                "risk_level": "UNKNOWN",
                "status": "UNKNOWN_EXPIRY"
            }
            
        days_remaining = (batch.exp_date - now).days
        
        if days_remaining <= 0:
            return {
                "days_remaining": days_remaining,
                "risk_level": "EXPIRED",
                "status": "EXPIRED"
            }
        elif days_remaining <= 7:
            risk = "CRITICAL"
        elif days_remaining <= 30:
            risk = "HIGH"
        elif days_remaining <= 90:
            risk = "MEDIUM"
        else:
            risk = "SAFE"
            
        return {
            "days_remaining": days_remaining,
            "risk_level": risk,
            "status": "ACTIVE"
        }
        
    @staticmethod
    def get_available_stock(medicine_id):
        """Returns the total available non-expired stock across all batches"""
        total = db.session.query(db.func.sum(MedicineBatch.quantity)).filter(
            MedicineBatch.medicine_id == medicine_id,
            MedicineBatch.quantity > 0,
            MedicineBatch.status.in_(['ACTIVE', 'UNKNOWN_EXPIRY'])
        ).scalar()
        return total or 0
        
    @staticmethod
    def sync_aggregate_stock(medicine_id):
        """Utility to recalculate Medicine.quantity from active batches"""
        medicine = Medicine.query.with_for_update().get(medicine_id)
        if not medicine:
            return False
            
        total = db.session.query(db.func.sum(MedicineBatch.quantity)).filter(
            MedicineBatch.medicine_id == medicine_id,
            MedicineBatch.status.in_(['ACTIVE', 'UNKNOWN_EXPIRY'])
        ).scalar()
        
        medicine.quantity = total or 0
        return True

    @classmethod
    def get_expiry_alerts(cls) -> dict:
        from datetime import timedelta

        from sqlalchemy import func

        from models.sale import Sale, SaleItem

        batches = MedicineBatch.query.filter(
            MedicineBatch.quantity > 0,
            MedicineBatch.status.in_(['ACTIVE', 'UNKNOWN_EXPIRY', 'EXPIRED'])
        ).all()

        results = []
        metrics = {
            'total_value_at_risk': 0.0,
            'expired_count': 0,
            'critical_count': 0,
            'high_count': 0,
            'medium_count': 0,
            'safe_count': 0,
            'insufficient_data_count': 0
        }

        now = datetime.utcnow().date()
        thirty_days_ago = now - timedelta(days=30)

        for batch in batches:
            medicine = batch.medicine
            risk_info = cls.get_expiry_risk(batch)

            recent_sales = db.session.query(func.sum(SaleItem.quantity))\
                .join(Sale, SaleItem.sale_id == Sale.sale_id)\
                .filter(
                    SaleItem.medicine_id == medicine.medicine_id,
                    Sale.date >= datetime.combine(thirty_days_ago, datetime.min.time())
                ).scalar() or 0

            daily_demand = float(recent_sales) / 30.0 if recent_sales > 0 else 0.0

            estimated_stock_at_expiry = None
            value_at_risk = 0.0

            if risk_info['days_remaining'] is not None and risk_info['days_remaining'] > 0:
                if daily_demand > 0:
                    estimated_consumption = daily_demand * risk_info['days_remaining']
                    estimated_stock_at_expiry = max(0, batch.quantity - estimated_consumption)
                else:
                    estimated_stock_at_expiry = batch.quantity

                if risk_info['risk_level'] in ['EXPIRED', 'CRITICAL', 'HIGH', 'MEDIUM']:
                    value_at_risk = estimated_stock_at_expiry * float(medicine.price)
                else:
                    value_at_risk = 0.0
            elif risk_info['risk_level'] == 'EXPIRED':
                estimated_stock_at_expiry = batch.quantity
                value_at_risk = batch.quantity * float(medicine.price)

            metrics['total_value_at_risk'] += value_at_risk

            r_level = risk_info['risk_level']
            if r_level == 'EXPIRED':
                metrics['expired_count'] += 1
            elif r_level == 'CRITICAL':
                metrics['critical_count'] += 1
            elif r_level == 'HIGH':
                metrics['high_count'] += 1
            elif r_level == 'MEDIUM':
                metrics['medium_count'] += 1
            elif r_level == 'SAFE':
                metrics['safe_count'] += 1
            elif r_level in ('INSUFFICIENT_DATA', 'UNKNOWN'):
                metrics['insufficient_data_count'] += 1

            results.append({
                'batch_id': batch.batch_id,
                'medicine_name': medicine.name,
                'batch_no': batch.batch_no,
                'mfg_date': batch.mfg_date.isoformat() if batch.mfg_date else None,
                'exp_date': batch.exp_date.isoformat() if batch.exp_date else None,
                'current_quantity': batch.quantity,
                'days_remaining': risk_info['days_remaining'],
                'risk_level': r_level,
                'status': risk_info['status'],
                'daily_demand': round(daily_demand, 2),
                'estimated_stock_at_expiry': round(estimated_stock_at_expiry) if estimated_stock_at_expiry is not None else None,
                'value_at_risk': round(value_at_risk, 2)
            })

        return {
            'metrics': metrics,
            'batches': results
        }

    @classmethod
    def get_reconciliation(cls) -> dict:
        """
        Stock reconciliation invariant query (Phase 5.1):
        medicines.quantity must equal the sum of ACTIVE batch quantities.
        """
        query = db.text("""
            SELECT m.medicine_id, m.name, m.quantity AS cached, COALESCE(SUM(b.quantity), 0) AS batches
            FROM medicines m
            LEFT JOIN medicine_batches b ON b.medicine_id = m.medicine_id AND b.status = 'ACTIVE'
            GROUP BY m.medicine_id, m.name, m.quantity
            HAVING m.quantity <> COALESCE(SUM(b.quantity), 0)
        """)
        results = db.session.execute(query).fetchall()
        discrepancies = []
        for row in results:
            discrepancies.append({
                'medicine_id': row[0],
                'medicine_name': row[1],
                'aggregate_quantity': row[2],
                'batch_quantity': int(row[3]),
                'difference': row[2] - int(row[3])
            })
        return {
            'status': 'OK' if not discrepancies else 'DISCREPANCIES_FOUND',
            'discrepancies': discrepancies
        }

    @classmethod
    def reconcile_and_fix(cls) -> dict:
        """
        Repairs stock discrepancies by syncing aggregate quantity to active batches,
        or creating active batches for medicines that have quantity but no batches.
        """
        reconciliation = cls.get_reconciliation()
        fixed = []
        for disc in reconciliation['discrepancies']:
            med = Medicine.query.get(disc['medicine_id'])
            if not med:
                continue
            active_batches = MedicineBatch.query.filter_by(medicine_id=med.medicine_id, status='ACTIVE').all()
            if not active_batches:
                new_batch = MedicineBatch(
                    medicine_id=med.medicine_id,
                    batch_no=med.batch_no or f"BCH-SYNC-{med.medicine_id}",
                    mfg_date=med.mfg_date or (datetime.utcnow().date() - timedelta(days=30)),
                    exp_date=med.exp_date or (datetime.utcnow().date() + timedelta(days=365)),
                    quantity=med.quantity if med.quantity > 0 else 0,
                    status='ACTIVE'
                )
                db.session.add(new_batch)
                fixed.append({'medicine_id': med.medicine_id, 'action': 'created_active_batch', 'quantity': new_batch.quantity})
            else:
                batch_sum = sum(b.quantity for b in active_batches)
                med.quantity = batch_sum
                fixed.append({'medicine_id': med.medicine_id, 'action': 'synced_cached_quantity', 'new_quantity': batch_sum})
        db.session.commit()
        return {
            'fixed_count': len(fixed),
            'details': fixed
        }

