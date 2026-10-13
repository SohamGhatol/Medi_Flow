from flask import Blueprint, request
from services.medicine_service import MedicineService
from utils.responses import ok

customer_product_bp = Blueprint('customer_products', __name__)

@customer_product_bp.route('/products', methods=['GET'])
def get_products():
    """Get all available products for customers (public access)"""
    filters = {
        'search': request.args.get('search', ''),
        'type': request.args.get('type'),
        'category': request.args.get('category'),
        'company': request.args.get('company'),
        'min_price': request.args.get('min_price', type=float),
        'max_price': request.args.get('max_price', type=float),
        'sort': request.args.get('sort', 'name'),
        'page': request.args.get('page', 1, type=int),
        'per_page': request.args.get('per_page', 20, type=int)
    }
    return ok(MedicineService.get_catalog_products(filters))


@customer_product_bp.route('/products/<int:id>', methods=['GET'])
def get_product_detail(id):
    """Get detailed product information (public access)"""
    return ok(MedicineService.get_catalog_product(id))


@customer_product_bp.route('/products/featured', methods=['GET'])
def get_featured_products():
    """Get featured/popular products"""
    return ok(MedicineService.get_featured_catalog_products(limit=10))


@customer_product_bp.route('/categories', methods=['GET'])
def get_categories():
    """Get available product categories"""
    return ok(MedicineService.get_catalog_categories())


@customer_product_bp.route('/search-suggestions', methods=['GET'])
def search_suggestions():
    """Get search suggestions for autocomplete"""
    query = request.args.get('q', '')
    if len(query) < 2:
        return ok([])
    suggestions = MedicineService.get_search_suggestions(query, limit=5)
    return ok([s['name'] for s in suggestions])


@customer_product_bp.route('/check-availability', methods=['POST'])
def check_availability():
    """Check if products are available in requested quantities"""
    data = request.get_json() or {}
    items = data.get('items', [])
    return ok(MedicineService.check_availability(items))
