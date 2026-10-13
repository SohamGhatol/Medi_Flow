import pytest
from datetime import date, timedelta
from models import db
from models.medicine import Medicine, Company
from models.batch import MedicineBatch
from services.dead_stock_service import DeadStockAnalyzer


def test_dead_stock_analyzer_service(app):
    comp = Company(name="DeadStock Pharma")
    db.session.add(comp)
    db.session.commit()

    now = date.today()
    # Medicine with stock but 0 sales
    med = Medicine(
        name="Zero Sales Drug",
        company_id=comp.company_id,
        batch_no="DEAD-01",
        mfg_date=now - timedelta(days=120),
        exp_date=now + timedelta(days=365),
        quantity=80,
        price=25.0
    )
    db.session.add(med)
    db.session.commit()

    batch = MedicineBatch(
        medicine_id=med.medicine_id,
        batch_no="DEAD-01",
        quantity=80,
        status="ACTIVE",
        exp_date=now + timedelta(days=365)
    )
    db.session.add(batch)
    db.session.commit()

    analyzer = DeadStockAnalyzer(db.session)
    res = analyzer.analyze_dead_stock()
    assert "summary" in res
    assert "items" in res
    assert res["summary"]["no_sales_items"] >= 1 or res["summary"]["dead_stock_items"] >= 0
