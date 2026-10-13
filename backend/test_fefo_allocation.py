import unittest
from app import create_app
from models import db
from models.medicine import Medicine, Company
from models.batch import MedicineBatch
from services.inventory_service import InventoryService, InsufficientStockError
from datetime import datetime, timedelta

class FEFOTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        
        # Create a company first
        self.company = Company(name="Test Company")
        db.session.add(self.company)
        db.session.flush()
        
        # Create a test medicine
        self.medicine = Medicine(
            name="Test FEFO Med",
            company_id=self.company.company_id,
            batch_no="LEGACY_TEST",
            mfg_date=datetime.utcnow().date(),
            exp_date=datetime.utcnow().date() + timedelta(days=365),
            price=10.0,
            quantity=0,
            min_stock=10,
            product_type="OTC"
        )
        db.session.add(self.medicine)
        db.session.commit()
        
        # Create batches with different exp_dates
        now = datetime.utcnow().date()
        self.batch_soon = MedicineBatch(
            medicine_id=self.medicine.medicine_id,
            batch_no="B1",
            exp_date=now + timedelta(days=5),
            quantity=10,
            status='ACTIVE'
        )
        self.batch_later = MedicineBatch(
            medicine_id=self.medicine.medicine_id,
            batch_no="B2",
            exp_date=now + timedelta(days=30),
            quantity=20,
            status='ACTIVE'
        )
        self.batch_expired = MedicineBatch(
            medicine_id=self.medicine.medicine_id,
            batch_no="B3",
            exp_date=now - timedelta(days=5),
            quantity=15,
            status='EXPIRED'
        )
        db.session.add_all([self.batch_soon, self.batch_later, self.batch_expired])
        db.session.commit()
        
        # Sync aggregate
        InventoryService.sync_aggregate_stock(self.medicine.medicine_id)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
        
    def test_sync_aggregate(self):
        med = Medicine.query.get(self.medicine.medicine_id)
        self.assertEqual(med.quantity, 30) # 10 (B1) + 20 (B2)
        
    def test_allocate_fefo_exact(self):
        allocations = InventoryService.allocate_stock_fefo(self.medicine.medicine_id, 5, 'sale', 1)
        db.session.commit()
        
        self.assertEqual(len(allocations), 1)
        self.assertEqual(allocations[0].batch_id, self.batch_soon.batch_id)
        self.assertEqual(allocations[0].quantity, 5)
        
        # Check remaining
        self.assertEqual(self.batch_soon.quantity, 5)
        self.assertEqual(self.batch_later.quantity, 20)
        self.assertEqual(Medicine.query.get(self.medicine.medicine_id).quantity, 25)
        
    def test_allocate_fefo_spillover(self):
        allocations = InventoryService.allocate_stock_fefo(self.medicine.medicine_id, 15, 'sale', 1)
        db.session.commit()
        
        self.assertEqual(len(allocations), 2)
        self.assertEqual(allocations[0].batch_id, self.batch_soon.batch_id)
        self.assertEqual(allocations[0].quantity, 10)
        self.assertEqual(allocations[1].batch_id, self.batch_later.batch_id)
        self.assertEqual(allocations[1].quantity, 5)
        
        self.assertEqual(self.batch_soon.quantity, 0)
        self.assertEqual(self.batch_soon.status, 'DEPLETED')
        self.assertEqual(self.batch_later.quantity, 15)
        
    def test_allocate_fefo_insufficient(self):
        with self.assertRaises(InsufficientStockError):
            InventoryService.allocate_stock_fefo(self.medicine.medicine_id, 50, 'sale', 1)

if __name__ == '__main__':
    unittest.main()
