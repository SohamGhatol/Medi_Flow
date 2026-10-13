import pytest
from datetime import date, timedelta
from models import db
from models.medicine import Medicine, Company
from models.supplier import Supplier
from models.user import Role
from services.admin_service import AdminService
from services.medicine_service import MedicineService
from services.report_service import ReportService
from chatbot.training_system import save_model, load_model
from chatbot.chatbot_engine_v2 import ChatbotEngineV2, Intent


class _DummyIntentModel:
    def predict(self, X):
        return [Intent.TRACK_ORDER]


class _DummyVectorizer:
    def transform(self, texts):
        return texts


def test_supplier_model(app):
    supplier = Supplier(
        name="Global Pharma Care",
        contact="9876543210",
        email="info@globalpharma.com",
        address="Sector 18, Gurugram",
        lead_time_days=4
    )
    db.session.add(supplier)
    db.session.commit()

    assert supplier.supplier_id is not None
    assert supplier.lead_time_days == 4
    d = supplier.to_dict()
    assert d["name"] == "Global Pharma Care"

    db.session.delete(supplier)
    db.session.commit()


def test_admin_service_crud_lifecycle(app):
    role = Role.query.first()
    if not role:
        role = Role(role_name="Admin")
        db.session.add(role)
        db.session.commit()

    roles = AdminService.get_roles()
    assert len(roles) >= 1

    # Company lifecycle
    comp_res = AdminService.create_company({"name": "Admin Test Pharma", "contact": "9999", "address": "Test"})
    assert comp_res["company_id"] is not None
    comp = AdminService.get_company(comp_res["company_id"])
    assert comp["name"] == "Admin Test Pharma"
    AdminService.update_company(comp_res["company_id"], {"name": "Admin Test Pharma Updated"})
    comp_updated = AdminService.get_company(comp_res["company_id"])
    assert comp_updated["name"] == "Admin Test Pharma Updated"
    AdminService.delete_company(comp_res["company_id"])


def test_medicine_service_lifecycle(app):
    company = Company.query.first() or Company(name="Pharma Corp")
    db.session.add(company)
    db.session.commit()

    resp, code = MedicineService.create_medicine({
        'name': 'MedService Antibiotic',
        'company_id': company.company_id,
        'batch_no': 'MS-001',
        'mfg_date': date.today().isoformat(),
        'exp_date': (date.today() + timedelta(days=300)).isoformat(),
        'quantity': 40,
        'price': 12.5,
        'product_type': 'OTC'
    })
    assert code == 201
    med_id = resp['medicine_id']

    # Retrieve
    med_data = MedicineService.get_medicine(med_id)
    assert med_data['name'] == 'MedService Antibiotic'
    assert med_data['quantity'] == 40

    # Add batch
    b_resp, b_code = MedicineService.add_batch(med_id, {
        'batch_no': 'MS-002',
        'mfg_date': date.today().isoformat(),
        'exp_date': (date.today() + timedelta(days=200)).isoformat(),
        'quantity': 20
    })
    assert b_code == 201
    assert b_resp['total_quantity'] == 60

    # List batches
    batches = MedicineService.get_batches(med_id)
    assert len(batches) == 2


def test_medicine_service_catalog_queries(app):
    catalog = MedicineService.get_catalog_products({"page": 1, "per_page": 5})
    assert "products" in catalog
    assert "pagination" in catalog

    cats = MedicineService.get_catalog_categories()
    assert isinstance(cats, list)

    featured = MedicineService.get_featured_catalog_products(limit=4)
    assert isinstance(featured, list)


def test_report_service_stats_and_expiry(app):
    stats = ReportService.get_dashboard_stats()
    assert 'total_medicines' in stats
    assert 'sales_period_total' in stats

    expiry_list = ReportService.get_expiry_list(days=365)
    assert isinstance(expiry_list, list)


def test_chatbot_save_and_load_model(app):
    save_model(_DummyIntentModel(), _DummyVectorizer())
    bundle = load_model()
    assert bundle is not None
    assert "model" in bundle
    assert "vectorizer" in bundle

    engine = ChatbotEngineV2()
    # Query that regex would return UNKNOWN for
    intent, _ = engine.detect_intent("xyzabc random gibberish phrase")
    assert intent == Intent.TRACK_ORDER
