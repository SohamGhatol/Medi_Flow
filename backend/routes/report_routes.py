from flask import Blueprint, request, jsonify
from auth.decorators import token_required
from services.report_service import ReportService
from services.dead_stock_service import DeadStockAnalyzer
from models import db

report_bp = Blueprint('reports', __name__)


@report_bp.route('/dashboard', methods=['GET'])
@token_required
def dashboard_stats(current_user):
    """Get dashboard statistics"""
    stats = ReportService.get_dashboard_stats()
    return jsonify(stats), 200


@report_bp.route('/sales-summary', methods=['GET'])
@token_required
def sales_summary(current_user):
    """Get sales summary"""
    period = request.args.get('period', 'monthly')
    limit = int(request.args.get('limit', 10))
    summary = ReportService.get_sales_summary(period=period, limit=limit)
    return jsonify(summary), 200


@report_bp.route('/top-medicines', methods=['GET'])
@token_required
def top_medicines(current_user):
    """Get top selling medicines"""
    limit = int(request.args.get('limit', 10))
    medicines = ReportService.get_top_medicines(limit=limit)
    return jsonify(medicines), 200


@report_bp.route('/expiry-list', methods=['GET'])
@token_required
def expiry_list(current_user):
    """Get list of medicines expiring soon"""
    result = ReportService.get_expiry_list(days=90)
    return jsonify(result), 200


@report_bp.route('/export/<table>', methods=['GET'])
@token_required
def export_table(current_user, table):
    """Export table data as CSV"""
    csv_data = ReportService.export_table_csv(table)
    return jsonify({
        'filename': f'{table}.csv',
        'data': csv_data
    }), 200


@report_bp.route('/dead-stock', methods=['GET'])
@token_required
def get_dead_stock(current_user):
    """Dead stock risk analysis"""
    analyzer = DeadStockAnalyzer(db.session)
    result = analyzer.analyze_dead_stock()
    return jsonify(result), 200