"""
Routes for chatbot training, feedback, and analytics
"""

import logging
from flask import Blueprint, request, jsonify
from auth.decorators import token_required
from chatbot.training_system import ChatbotTrainingSystem

logger = logging.getLogger(__name__)

training_bp = Blueprint('chatbot_training', __name__)

# Initialize training system
training_system = ChatbotTrainingSystem()

@training_bp.route('/feedback', methods=['POST'])
def submit_feedback():
    """Submit user feedback for a chatbot response"""
    try:
        data = request.get_json()
        
        if not data or 'log_id' not in data or 'feedback_type' not in data:
            return jsonify({'message': 'log_id and feedback_type are required'}), 400
        
        log_id = data['log_id']
        feedback_type = data['feedback_type']
        feedback_data = data.get('feedback_data', {})
        
        success = training_system.record_feedback(log_id, feedback_type, feedback_data)
        
        if success:
            return jsonify({'message': 'Feedback recorded successfully'}), 200
        else:
            return jsonify({'message': 'Error recording feedback'}), 500
            
    except Exception as e:
        logger.error("Feedback error: %s", e, exc_info=True)
        return jsonify({'message': 'Error processing feedback', 'error': 'Internal server error'}), 500

@training_bp.route('/analytics', methods=['GET'])
@token_required
def get_analytics(current_user):
    """Get chatbot performance analytics (Admin only)"""
    try:
        insights = training_system.get_training_insights()
        return jsonify(insights), 200
    except Exception as e:
        logger.error("Analytics error: %s", e, exc_info=True)
        return jsonify({'message': 'Error retrieving analytics', 'error': 'Internal server error'}), 500

@training_bp.route('/analytics/intent-accuracy', methods=['GET'])
@token_required
def get_intent_accuracy(current_user):
    """Get intent classification accuracy metrics"""
    try:
        intent = request.args.get('intent')
        accuracy = training_system.get_intent_accuracy(intent)
        return jsonify(accuracy), 200
    except Exception as e:
        logger.error("Intent accuracy error: %s", e, exc_info=True)
        return jsonify({'message': 'Error retrieving intent accuracy', 'error': 'Internal server error'}), 500

@training_bp.route('/analytics/drug-recognition', methods=['GET'])
@token_required
def get_drug_recognition_accuracy(current_user):
    """Get drug name recognition accuracy metrics"""
    try:
        accuracy = training_system.get_drug_recognition_accuracy()
        return jsonify(accuracy), 200
    except Exception as e:
        logger.error("Drug recognition accuracy error: %s", e, exc_info=True)
        return jsonify({'message': 'Error retrieving drug recognition accuracy', 'error': 'Internal server error'}), 500

@training_bp.route('/analytics/ratings', methods=['GET'])
@token_required
def get_average_ratings(current_user):
    """Get average user ratings for responses"""
    try:
        intent = request.args.get('intent')
        avg_rating = training_system.get_average_rating(intent)
        
        return jsonify({
            'intent': intent if intent else 'all',
            'average_rating': avg_rating
        }), 200
    except Exception as e:
        logger.error("Ratings error: %s", e, exc_info=True)
        return jsonify({'message': 'Error retrieving ratings', 'error': 'Internal server error'}), 500

@training_bp.route('/export', methods=['GET'])
@token_required
def export_training_data(current_user):
    """Export training data for backup or analysis (Admin only)"""
    try:
        filepath = training_system.export_training_data()
        return jsonify({
            'message': 'Training data exported successfully',
            'filepath': filepath
        }), 200
    except Exception as e:
        logger.error("Export error: %s", e, exc_info=True)
        return jsonify({'message': 'Error exporting training data', 'error': 'Internal server error'}), 500

@training_bp.route('/import', methods=['POST'])
@token_required
def import_training_data(current_user):
    """Import training data from file (Admin only)"""
    try:
        data = request.get_json()
        
        if not data or 'filepath' not in data:
            return jsonify({'message': 'filepath is required'}), 400
        
        filepath = data['filepath']
        success = training_system.import_training_data(filepath)
        
        if success:
            return jsonify({'message': 'Training data imported successfully'}), 200
        else:
            return jsonify({'message': 'Error importing training data'}), 500
            
    except Exception as e:
        logger.error("Import error: %s", e, exc_info=True)
        return jsonify({'message': 'Error importing training data', 'error': 'Internal server error'}), 500


@training_bp.route('/retrain', methods=['POST'])
@token_required
def retrain_model(current_user):
    """Retrain intent classifier and persist artifact (Admin only)"""
    try:
        result = training_system.retrain_intent_model()
        return jsonify({
            'message': 'Chatbot intent model retrained and saved successfully',
            'details': result
        }), 200
    except Exception as e:
        logger.error("Retrain error: %s", e, exc_info=True)
        return jsonify({'message': 'Error retraining model', 'error': 'Internal server error'}), 500
