"""
Tasks Blueprint - Handles all task-related operations.
Supports CRUD, status updates, and filtering.
"""
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime
from sqlalchemy import or_, and_

from app.extensions import db
from app.models.task import Task
from app.models.project import Project
from app.models.user import User

# Create the blueprint
tasks_bp = Blueprint('tasks', __name__, url_prefix='/api/v1')


# ---------- Helper Functions (Internal) ----------

def get_project_or_403(project_id, current_user_id):
    """
    Fetch a project and check if the current user is a member.
    Returns: (project, error_response, status_code)
    """
    project = Project.query.get(project_id)
    if not project:
        return None, jsonify({"error": "Project not found"}), 404
    
    if not project.is_member(current_user_id):
        return None, jsonify({"error": "You are not a member of this project"}), 403
    
    return project, None, None


def get_task_or_404(task_id, current_user_id):
    """
    Fetch a task and check if the user is a member of its project.
    Returns: (task, error_response, status_code)
    """
    task = Task.query.get(task_id)
    if not task:
        return None, jsonify({"error": "Task not found"}), 404
    
    # Check if user is a member of the task's project
    project = Project.query.get(task.project_id)
    if not project or not project.is_member(current_user_id):
        return None, jsonify({"error": "You don't have access to this task"}), 403
    
    return task, None, None


# ---------- Routes ----------

@tasks_bp.route('/projects/<int:project_id>/tasks', methods=['GET'])
@jwt_required()
def list_tasks(project_id):
    """
    List all tasks in a project with optional filters.
    Query params:
      - status: 'todo', 'in_progress', 'done'
      - assignee: user_id (int)
      - search: string (searches title and description)
    Returns: List of tasks with pagination (will add pagination later).
    """
    current_user_id = int(get_jwt_identity())
    
    # Check project access
    project, error, status = get_project_or_403(project_id, current_user_id)
    if error:
        return error, status
    
    # Build the base query
    query = Task.query.filter_by(project_id=project_id)
    
    # Apply filters
    status_filter = request.args.get('status')
    if status_filter:
        # Validate status value
        if status_filter not in ['todo', 'in_progress', 'done']:
            return jsonify({"error": "Invalid status. Must be 'todo', 'in_progress', or 'done'"}), 400
        query = query.filter_by(status=status_filter)
    
    assignee_filter = request.args.get('assignee')
    if assignee_filter:
        try:
            assignee_id = int(assignee_filter)
            query = query.filter_by(assignee_id=assignee_id)
        except ValueError:
            return jsonify({"error": "Invalid assignee ID"}), 400
    
    search_term = request.args.get('search')
    if search_term:
        # Search in title and description
        query = query.filter(
            or_(
                Task.title.ilike(f'%{search_term}%'),
                Task.description.ilike(f'%{search_term}%')
            )
        )
    
    # Order by creation date (newest first)
    query = query.order_by(Task.created_at.desc())
    
    # Execute query
    tasks = query.all()
    
    return jsonify([task.to_dict(include_attachments=False) for task in tasks]), 200


@tasks_bp.route('/projects/<int:project_id>/tasks', methods=['POST'])
@jwt_required()
def create_task(project_id):
    """
    Create a new task inside a project.
    Expected JSON:
    {
        "title": "Task title",
        "description": "Optional description",
        "assignee_id": 2,        # Optional (user ID)
        "due_date": "2026-07-01" # Optional (YYYY-MM-DD)
    }
    Returns: Created task details.
    """
    current_user_id = int(get_jwt_identity())
    
    # Check project access
    project, error, status = get_project_or_403(project_id, current_user_id)
    if error:
        return error, status
    
    # Validate input
    if not request.is_json:
        return jsonify({"error": "Missing JSON in request"}), 400
    
    data = request.get_json()
    title = data.get('title', '').strip()
    description = data.get('description', '').strip()
    assignee_id = data.get('assignee_id')
    due_date_str = data.get('due_date')
    
    # Validate required fields
    if not title:
        return jsonify({"error": "Task title is required"}), 400
    
    # Validate assignee (if provided)
    if assignee_id:
        assignee = User.query.get(assignee_id)
        if not assignee:
            return jsonify({"error": "Assignee user not found"}), 404
        # Check if assignee is a member of the project
        if not project.is_member(assignee_id):
            return jsonify({"error": "Assignee must be a member of this project"}), 400
    
    # Validate due date (if provided)
    due_date = None
    if due_date_str:
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
        except ValueError:
            return jsonify({"error": "Invalid due_date format. Use YYYY-MM-DD"}), 400
    
    # Create task
    try:
        new_task = Task(
            title=title,
            description=description or None,
            project_id=project_id,
            assignee_id=assignee_id or None,
            due_date=due_date
        )
        db.session.add(new_task)
        db.session.commit()
        
        return jsonify({
            "message": "Task created successfully",
            "task": new_task.to_dict(include_attachments=False)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Create task error: {str(e)}")
        return jsonify({"error": "Failed to create task"}), 500


@tasks_bp.route('/tasks/<int:task_id>', methods=['GET'])
@jwt_required()
def get_task(task_id):
    """
    Get a single task's details (without attachments for now).
    Accessible to all members of the project.
    """
    current_user_id = int(get_jwt_identity())
    
    task, error, status = get_task_or_404(task_id, current_user_id)
    if error:
        return error, status
    
    return jsonify(task.to_dict(include_attachments=False)), 200


@tasks_bp.route('/tasks/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_task(task_id):
    """
    Update task details (title, description, assignee, due_date).
    Expected JSON: (all fields optional, only provided fields will be updated)
    {
        "title": "Updated title",
        "description": "Updated description",
        "assignee_id": 3,
        "due_date": "2026-07-15"
    }
    Accessible to all members of the project.
    """
    current_user_id = int(get_jwt_identity())
    
    task, error, status = get_task_or_404(task_id, current_user_id)
    if error:
        return error, status
    
    # Validate input
    if not request.is_json:
        return jsonify({"error": "Missing JSON in request"}), 400
    
    data = request.get_json()
    
    # Update title
    if 'title' in data:
        title = data['title'].strip()
        if not title:
            return jsonify({"error": "Title cannot be empty"}), 400
        task.title = title
    
    # Update description
    if 'description' in data:
        task.description = data['description'].strip() or None
    
    # Update assignee
    if 'assignee_id' in data:
        assignee_id = data['assignee_id']
        if assignee_id:
            assignee = User.query.get(assignee_id)
            if not assignee:
                return jsonify({"error": "Assignee user not found"}), 404
            # Check if assignee is a member of the project
            project = Project.query.get(task.project_id)
            if not project.is_member(assignee_id):
                return jsonify({"error": "Assignee must be a member of this project"}), 400
        task.assignee_id = assignee_id or None
    
    # Update due date
    if 'due_date' in data:
        due_date_str = data['due_date']
        if due_date_str:
            try:
                task.due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
            except ValueError:
                return jsonify({"error": "Invalid due_date format. Use YYYY-MM-DD"}), 400
        else:
            task.due_date = None
    
    try:
        db.session.commit()
        return jsonify({
            "message": "Task updated successfully",
            "task": task.to_dict(include_attachments=False)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Update task error: {str(e)}")
        return jsonify({"error": "Failed to update task"}), 500


@tasks_bp.route('/tasks/<int:task_id>/status', methods=['PATCH'])
@jwt_required()
def update_task_status(task_id):
    """
    Update only the task's status.
    Expected JSON: { "status": "in_progress" }
    Valid statuses: 'todo', 'in_progress', 'done'
    Accessible to all members of the project.
    """
    current_user_id = int(get_jwt_identity())
    
    task, error, status = get_task_or_404(task_id, current_user_id)
    if error:
        return error, status
    
    # Validate input
    if not request.is_json:
        return jsonify({"error": "Missing JSON in request"}), 400
    
    data = request.get_json()
    new_status = data.get('status', '').lower()
    
    # Validate status
    valid_statuses = ['todo', 'in_progress', 'done']
    if new_status not in valid_statuses:
        return jsonify({
            "error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        }), 400
    
    # Update status
    task.status = new_status
    
    try:
        db.session.commit()
        return jsonify({
            "message": f"Task status updated to '{new_status}'",
            "task": task.to_dict(include_attachments=False)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Update status error: {str(e)}")
        return jsonify({"error": "Failed to update task status"}), 500


@tasks_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    """
    Delete a task.
    Accessible to all members of the project.
    """
    current_user_id = int(get_jwt_identity())
    
    task, error, status = get_task_or_404(task_id, current_user_id)
    if error:
        return error, status
    
    try:
        db.session.delete(task)
        db.session.commit()
        return jsonify({"message": "Task deleted successfully"}), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Delete task error: {str(e)}")
        return jsonify({"error": "Failed to delete task"}), 500