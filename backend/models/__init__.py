from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Import all models so create_all() and migrations see them
from models.user import Role, User
from models.medicine import Company, Medicine
from models.sale import Sale, SaleItem
from models.purchase import Purchase
from models.customer import Customer, CartItem
from models.order import Order, OrderItem, OrderStatusHistory
from models.batch import MedicineBatch, SaleBatchAllocation, OrderBatchAllocation
from models.chatbot_kb import ChatbotKB, ChatbotLog
from models.prescription_ocr import PrescriptionOCRResult, PrescriptionMedicineExtraction
from models.supplier import Supplier

__all__ = [
    'db',
    'User',
    'Role',
    'Customer',
    'CartItem',
    'Medicine',
    'Company',
    'Sale',
    'Purchase',
    'Order',
    'OrderItem',
    'OrderStatusHistory',
    'MedicineBatch',
    'SaleBatchAllocation',
    'OrderBatchAllocation',
    'ChatbotKB',
    'ChatbotLog',
    'PrescriptionOCRResult',
    'PrescriptionMedicineExtraction',
]