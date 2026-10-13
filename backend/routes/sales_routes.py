from flask import Blueprint, request, jsonify
from auth.decorators import token_required
from services.sales_service import SalesService
from services.invoice_service import InvoiceService
from models.sale import Sale
from errors import ValidationError, NotFoundError

sales_bp = Blueprint('sales', __name__)


@sales_bp.route('/', methods=['GET'])
@token_required
def get_sales(current_user):
    """Get all sales with optional filtering"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    medicine_id = request.args.get('medicine_id')

    sales = SalesService.list_sales(start_date=start_date, end_date=end_date, medicine_id=medicine_id)
    return jsonify(sales), 200


@sales_bp.route('/', methods=['POST'])
@token_required
def create_sale(current_user):
    """Create a new sale (supports single item or multi-item list)"""
    data = request.get_json() or {}

    cashier_id = getattr(current_user, 'user_id', None)
    customer_name = data.get('customer_name')
    payment_method = data.get('payment_method', 'Cash')

    # Normalize items
    if 'items' in data and isinstance(data['items'], list):
        items = data['items']
    else:
        # Legacy single-item payload
        if 'medicine_id' not in data or 'quantity' not in data:
            raise ValidationError("Missing required field: medicine_id and quantity or items list")
        items = [{
            'medicine_id': data['medicine_id'],
            'quantity': data['quantity'],
            'price': data.get('price')
        }]

    sale = SalesService.create_sale(
        cashier_id=cashier_id,
        customer_name=customer_name,
        items=items,
        payment_method=payment_method
    )

    return jsonify({
        'message': 'Sale created successfully',
        'sale_id': sale.sale_id,
        'total': float(sale.total),
        'sale': sale.to_dict()
    }), 201


@sales_bp.route('/<int:id>', methods=['GET'])
@token_required
def get_sale(current_user, id):
    """Get a specific sale by ID"""
    sale_data = SalesService.get_sale(id)
    return jsonify(sale_data), 200


@sales_bp.route('/invoice/<int:id>', methods=['GET'])
@token_required
def generate_invoice(current_user, id):
    """Generate PDF invoice for a sale"""
    sale = Sale.query.get(id)
    if not sale:
        raise NotFoundError('Sale not found')

    pdf_base64 = InvoiceService.generate_base64_invoice(sale)
    return jsonify({
        'filename': f'invoice_{sale.sale_id}.pdf',
        'data': pdf_base64
    }), 200