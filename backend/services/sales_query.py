from sqlalchemy import func

from models import db
from models.sale import Sale, SaleItem


def units_sold_by_medicine(since):
    """
    Returns a query yielding (medicine_id, units) for all sales on or after `since`.
    Uses SaleItem joined with Sale.
    """
    return (
        db.session.query(SaleItem.medicine_id, func.sum(SaleItem.quantity).label("units"))
        .join(Sale, Sale.sale_id == SaleItem.sale_id)
        .filter(Sale.date >= since)
        .group_by(SaleItem.medicine_id)
    )
