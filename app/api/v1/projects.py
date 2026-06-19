"""
Projects Blueprint - Handles all project-related operations.
Includes member management.
"""
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import IntegrityError
from datetime import datetime

from app.extensions import db
from app.models.user import User
from app.models.project import Project, project_members

# Create the blueprint
projects_bp = Blueprint('projects', __name__, url_prefix='/api/v1/projects')


# ---------- Helper Functions (Internal) ----------

def get_user_or_404(user_id):
    """Fetch a user by ID, or return None if not found (with error response)."""
    user = User.query.get(user_id)
    if not user:
        return None, jsonify({"error": "User not found"}), 404
    return user, None, None


def get_project_or_404(project_id, current_user_id):
    """
    Fetch a project and check if the current user is a member.
    Returns: (project, error_response, status_code)
    If project not found or user not a member, returns error.
    """
    project = Project.query.get(project_id)
    if not project:
        return None, jsonify({"error": "Project not found"}), 404
    
    # Check if user is a member (or owner, as owner is also a member via our logic)
    if not project.is_member(current_user_id):
        return None, jsonify({"error": "You are not a member of this project"}), 403
    
    return project, None, None


# ---------- Public Routes (All require JWT) ----------

@projects_bp.route('', methods=['GET'])
@jwt_required()
def list_projects():
    """
    List all projects where the current user is a member (owner or member).
    Query params: (none for now, will add pagination later)
    Returns: List of projects with basic info.
    """
    current_user_id = int(get_jwt_identity())
    
    # Query: projects where user is owner OR projects where user is member
    # We use a union or two queries. Using SQLAlchemy's OR condition.
    projects = Project.query.filter(
        (Project.owner_id == current_user_id) | 
        (Project.members.any(id=current_user_id))
    ).all()
    
    # Convert to JSON (without including full members list to keep response light)
    result = [p.to_dict(include_members=False) for p in projects]
    return jsonify(result), 200


@projects_bp.route('', methods=['POST'])
@jwt_required()
def create_project():
    """
    Create a new project. The current user becomes the owner and is added as a member.
    Expected JSON: { "name": "Project Name", "description": "Optional description" }
    Returns: Project details + 201 Created.
    """
    current_user_id = int(get_jwt_identity())
    
    # 1. Validate input
    if not request.is_json:
        return jsonify({"error": "Missing JSON in request"}), 400
    
    data = request.get_json()
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()
    
    if not name:
        return jsonify({"error": "Project name is required"}), 400
    
    # 2. Create project
    try:
        new_project = Project(
            name=name,
            description=description or None,  # Empty string becomes NULL
            owner_id=current_user_id
        )
        db.session.add(new_project)
        db.session.flush()  # Get the project ID without committing yet
        
        # 3. Add the owner as a member (using the association table directly)
        # Since the owner is already a member by definition, we add them to the project_members table.
        # SQLAlchemy's relationship handles this.
        new_project.members.append(User.query.get(current_user_id))
        
        db.session.commit()
        
        return jsonify({
            "message": "Project created successfully",
            "project": new_project.to_dict(include_members=True)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Create project error: {str(e)}")
        return jsonify({"error": "Failed to create project"}), 500


@projects_bp.route('/<int:project_id>', methods=['GET'])
@jwt_required()
def get_project(project_id):
    """
    Get a single project's details (including members list).
    Only accessible to members of the project.
    """
    current_user_id = int(get_jwt_identity())
    
    project, error, status = get_project_or_404(project_id, current_user_id)
    if error:
        return error, status
    
    return jsonify(project.to_dict(include_members=True)), 200


@projects_bp.route('/<int:project_id>', methods=['PUT'])
@jwt_required()
def update_project(project_id):
    """
    Update project name/description.
    Only the OWNER can update.
    Expected JSON: { "name": "New Name", "description": "New desc" }
    """
    current_user_id = int(get_jwt_identity())
    
    project, error, status = get_project_or_404(project_id, current_user_id)
    if error:
        return error, status
    
    # Check ownership
    if not project.is_owner(current_user_id):
        return jsonify({"error": "Only the project owner can update this project"}), 403
    
    # Validate input
    if not request.is_json:
        return jsonify({"error": "Missing JSON in request"}), 400
    
    data = request.get_json()
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()
    
    if name:
        project.name = name
    if description is not None:  # Allow empty string to clear description
        project.description = description or None
    
    try:
        db.session.commit()
        return jsonify({
            "message": "Project updated successfully",
            "project": project.to_dict(include_members=True)
        }), 200
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Update project error: {str(e)}")
        return jsonify({"error": "Failed to update project"}), 500


@projects_bp.route('/<int:project_id>', methods=['DELETE'])
@jwt_required()
def delete_project(project_id):
    """
    Delete a project.
    Only the OWNER can delete.
    """
    current_user_id = int(get_jwt_identity())
    
    project, error, status = get_project_or_404(project_id, current_user_id)
    if error:
        return error, status
    
    # Check ownership
    if not project.is_owner(current_user_id):
        return jsonify({"error": "Only the project owner can delete this project"}), 403
    
    try:
        db.session.delete(project)
        db.session.commit()
        return jsonify({"message": "Project deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Delete project error: {str(e)}")
        return jsonify({"error": "Failed to delete project"}), 500


# ---------- Member Management Routes ----------

@projects_bp.route('/<int:project_id>/members', methods=['POST'])
@jwt_required()
def add_member(project_id):
    """
    Add a user to the project by email.
    Only the OWNER can add members.
    Expected JSON: { "email": "user@example.com" }
    """
    current_user_id = int(get_jwt_identity())
    
    project, error, status = get_project_or_404(project_id, current_user_id)
    if error:
        return error, status
    
    # Check ownership
    if not project.is_owner(current_user_id):
        return jsonify({"error": "Only the project owner can add members"}), 403
    
    # Validate input
    if not request.is_json:
        return jsonify({"error": "Missing JSON in request"}), 400
    
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    
    if not email:
        return jsonify({"error": "Email is required"}), 400
    
    # Find the user by email
    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": f"User with email '{email}' not found"}), 404
    
    # Check if already a member
    if project.is_member(user.id):
        return jsonify({"error": "User is already a member of this project"}), 409
    
    # Add user to project members
    try:
        project.members.append(user)
        db.session.commit()
        return jsonify({
            "message": f"User {user.name} added to project successfully",
            "project": project.to_dict(include_members=True)
        }), 200
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Add member error: {str(e)}")
        return jsonify({"error": "Failed to add member"}), 500


@projects_bp.route('/<int:project_id>/members/<int:user_id>', methods=['DELETE'])
@jwt_required()
def remove_member(project_id, user_id):
    """
    Remove a user from the project.
    Only the OWNER can remove members.
    """
    current_user_id = int(get_jwt_identity())
    
    project, error, status = get_project_or_404(project_id, current_user_id)
    if error:
        return error, status
    
    # Check ownership
    if not project.is_owner(current_user_id):
        return jsonify({"error": "Only the project owner can remove members"}), 403
    
    # Cannot remove the owner themselves
    if user_id == project.owner_id:
        return jsonify({"error": "Cannot remove the project owner"}), 400
    
    # Find the user
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    # Check if user is a member
    if not project.is_member(user_id):
        return jsonify({"error": "User is not a member of this project"}), 409
    
    # Remove user from project
    try:
        project.members.remove(user)
        db.session.commit()
        return jsonify({
            "message": f"User {user.name} removed from project successfully",
            "project": project.to_dict(include_members=True)
        }), 200
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Remove member error: {str(e)}")
        return jsonify({"error": "Failed to remove member"}), 500