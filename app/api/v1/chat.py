from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.message import Message
from app.models.project import Project

chat_bp = Blueprint('chat', __name__, url_prefix='/api/v1')

@chat_bp.route('/projects/<int:project_id>/messages', methods=['GET'])
@jwt_required()
def get_chat_history(project_id):
    current_user_id = get_jwt_identity()
    project = Project.query.get(project_id)
    if not project or not project.is_member(current_user_id):
        return jsonify({"error": "Not a member"}), 403

    messages = Message.query.filter_by(project_id=project_id)\
        .order_by(Message.created_at.desc()).limit(50).all()
    messages.reverse()  # oldest first
    return jsonify([m.to_dict() for m in messages]), 200