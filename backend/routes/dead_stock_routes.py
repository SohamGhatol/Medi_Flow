from flask import Blueprint, jsonify, request
from auth.decorators import token_required, role_required
from constants import Role
from services.dead_stock_service import DeadStockAnalyzer
from models import db

dead_stock_bp = Blueprint('dead_stock', __name__)


@dead_stock_bp.route('', methods=['GET'])
@dead_stock_bp.route('/', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.MANAGER)
def get_dead_stock(current_user):
    """Dead stock inventory analytics endpoint"""
    analyzer = DeadStockAnalyzer(db.session)
    result = analyzer.analyze_dead_stock()
    return jsonify(result), 200
