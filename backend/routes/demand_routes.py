from flask import Blueprint, request, jsonify
from auth.decorators import token_required
from services.demand_service import DemandService

demand_bp = Blueprint('demand', __name__)


@demand_bp.route('/heatmap', methods=['GET'])
@token_required
def demand_heatmap(current_user):
    """Generate demand heatmap by day or hour"""
    days_param = int(request.args.get('days', 30))
    granularity = request.args.get('granularity', 'day')
    medicine_id = request.args.get('medicine_id', type=int)

    data = DemandService.get_heatmap(days_param=days_param, granularity=granularity, medicine_id=medicine_id)
    return jsonify(data), 200


@demand_bp.route('/trend', methods=['GET'])
@token_required
def demand_trend(current_user):
    """Generate demand trend for a medicine"""
    days_param = int(request.args.get('days', 30))
    medicine_id = request.args.get('medicine_id', type=int)

    data = DemandService.get_trend(days_param=days_param, medicine_id=medicine_id)
    return jsonify(data), 200


@demand_bp.route('/ranking', methods=['GET'])
@token_required
def demand_ranking(current_user):
    """Generate demand ranking"""
    days_param = int(request.args.get('days', 30))
    data = DemandService.get_ranking(days_param=days_param)
    return jsonify(data), 200
