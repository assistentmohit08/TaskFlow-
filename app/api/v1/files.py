"""
Files Blueprint - Handles file uploads, serving, and attachments.
Supports validation, thumbnail generation, and secure serving.
"""
import os
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app, send_from_directory
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from PIL import Image
import imghdr  # For detecting actual image type

from app.extensions import db
from app.models.task import Task
from app.models.project import Project
from app.models.attachment import FileAttachment
from app.models.user import User

# Create the blueprint
files_bp = Blueprint('files', __name__, url_prefix='/api/v1')


# ---------- Helper Functions (Internal) ----------

def get_task_or_403(task_id, current_user_id):
    """
    Fetch a task and check if the user is a member of its project.
    Returns: (task, error_response, status_code)
    """
    task = Task.query.get(task_id)
    if not task:
        return None, jsonify({"error": "Task not found"}), 404
    
    project = Project.query.get(task.project_id)
    if not project or not project.is_member(current_user_id):
        return None, jsonify({"error": "You don't have access to this task"}), 403
    
    return task, None, None


def allowed_file(filename):
    """
    Check if the file extension is allowed.
    """
    ALLOWED_EXTENSIONS = current_app.config.get('ALLOWED_EXTENSIONS', {'png', 'jpg', 'jpeg', 'pdf'})
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def validate_image(file_stream):
    """
    Validate that a file is actually an image (using imghdr).
    Returns: (is_image, detected_type)
    """
    # Read first 32 bytes to detect image type
    header = file_stream.read(32)
    file_stream.seek(0)  # Reset file pointer
    
    detected_type = imghdr.what(None, header)
    if detected_type:
        return True, detected_type
    return False, None


def generate_thumbnail(file_path, thumbnail_path, size=(200, 200)):
    """
    Generate a thumbnail for an image using Pillow.
    """
    try:
        with Image.open(file_path) as img:
            # Convert to RGB if necessary (for PNG with alpha)
            if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background
            elif img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Generate thumbnail
            img.thumbnail(size, Image.Resampling.LANCZOS)
            img.save(thumbnail_path, 'JPEG', quality=85)
            return True
    except Exception as e:
        current_app.logger.error(f"Thumbnail generation failed: {str(e)}")
        return False


# ---------- Routes ----------

@files_bp.route('/tasks/<int:task_id>/attachments', methods=['POST'])
@jwt_required()
def upload_attachment(task_id):
    """
    Upload a file attachment for a specific task.
    Expected: multipart/form-data with key 'file'
    Returns: File attachment details.
    """
    current_user_id = get_jwt_identity()
    
    # Check task access
    task, error, status = get_task_or_403(task_id, current_user_id)
    if error:
        return error, status
    
    # Check if file is present in request
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    
    # Check if filename is empty
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    # Validate file extension
    if not allowed_file(file.filename):
        return jsonify({
            "error": f"File type not allowed. Allowed: {', '.join(current_app.config.get('ALLOWED_EXTENSIONS', []))}"
        }), 400
    
    # Secure the filename
    original_filename = secure_filename(file.filename)
    
    # Generate unique filename to prevent collisions
    unique_id = str(uuid.uuid4())
    _, extension = os.path.splitext(original_filename)
    stored_filename = f"{unique_id}{extension}"
    
    # Create upload folder if it doesn't exist
    upload_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    os.makedirs(upload_folder, exist_ok=True)
    
    # Full path to save the file
    file_path = os.path.join(upload_folder, stored_filename)
    
    # Validate file size (already limited by MAX_CONTENT_LENGTH, but double-check)
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)
    
    max_size = current_app.config.get('MAX_CONTENT_LENGTH', 5 * 1024 * 1024)
    if file_size > max_size:
        return jsonify({"error": f"File exceeds maximum size of {max_size // (1024*1024)} MB"}), 400
    
    # Validate MIME type / actual content
    is_valid = True
    is_image = False
    file_type = None
    
    # Check if it's an image
    is_image, detected_type = validate_image(file)
    
    if is_image:
        # It's an image, validate extension matches
        if extension.lower() not in ['.jpg', '.jpeg', '.png']:
            return jsonify({"error": "Image files must be JPG or PNG"}), 400
    else:
        # Not an image, check if PDF
        # For PDF, we check the file header (magic bytes)
        header = file.read(4)
        file.seek(0)
        if header == b'%PDF':
            if extension.lower() != '.pdf':
                return jsonify({"error": "PDF files must have .pdf extension"}), 400
        else:
            # Unknown file type
            return jsonify({"error": "Unsupported file format"}), 400
    
    # Save the file
    try:
        file.save(file_path)
        
        # Generate thumbnail if it's an image
        thumbnail_filename = None
        if is_image:
            thumbnail_folder = os.path.join(upload_folder, 'thumbnails')
            os.makedirs(thumbnail_folder, exist_ok=True)
            thumbnail_filename = f"thumb_{stored_filename}"
            thumbnail_path = os.path.join(thumbnail_folder, thumbnail_filename)
            generate_thumbnail(file_path, thumbnail_path)
        
        # Create database record
        attachment = FileAttachment(
            filename=original_filename,
            file_path=stored_filename,  # Store only the filename, not full path
            task_id=task_id,
            uploaded_by=current_user_id
        )
        
        db.session.add(attachment)
        db.session.commit()
        
        # Return response
        response_data = attachment.to_dict()
        if thumbnail_filename:
            response_data['thumbnail_url'] = f"/api/v1/uploads/thumbnails/{thumbnail_filename}"
        
        return jsonify({
            "message": "File uploaded successfully",
            "attachment": response_data
        }), 201
        
    except Exception as e:
        db.session.rollback()
        # Clean up file if something went wrong
        if os.path.exists(file_path):
            os.remove(file_path)
        if thumbnail_filename and os.path.exists(thumbnail_path):
            os.remove(thumbnail_path)
            
        current_app.logger.error(f"File upload error: {str(e)}")
        return jsonify({"error": "Failed to upload file"}), 500


@files_bp.route('/tasks/<int:task_id>/attachments', methods=['GET'])
@jwt_required()
def list_attachments(task_id):
    """
    List all attachments for a specific task.
    """
    current_user_id = get_jwt_identity()
    
    # Check task access
    task, error, status = get_task_or_403(task_id, current_user_id)
    if error:
        return error, status
    
    attachments = FileAttachment.query.filter_by(task_id=task_id).all()
    
    return jsonify([att.to_dict() for att in attachments]), 200


@files_bp.route('/attachments/<int:attachment_id>', methods=['DELETE'])
@jwt_required()
def delete_attachment(attachment_id):
    """
    Delete an attachment (and remove the physical file).
    Only the uploader or a project member can delete.
    """
    current_user_id = get_jwt_identity()
    
    # Get the attachment
    attachment = FileAttachment.query.get(attachment_id)
    if not attachment:
        return jsonify({"error": "Attachment not found"}), 404
    
    # Check if user has access to the task
    task = Task.query.get(attachment.task_id)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    
    project = Project.query.get(task.project_id)
    if not project or not project.is_member(current_user_id):
        return jsonify({"error": "You don't have access to this attachment"}), 403
    
    # Check if user is the uploader or the task/project owner (optional extra permission)
    # We'll allow any member to delete (simplified)
    
    try:
        # Delete physical file
        upload_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
        file_path = os.path.join(upload_folder, attachment.file_path)
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # Delete thumbnail if exists
        thumbnail_folder = os.path.join(upload_folder, 'thumbnails')
        thumbnail_path = os.path.join(thumbnail_folder, f"thumb_{attachment.file_path}")
        if os.path.exists(thumbnail_path):
            os.remove(thumbnail_path)
        
        # Delete database record
        db.session.delete(attachment)
        db.session.commit()
        
        return jsonify({"message": "Attachment deleted successfully"}), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Delete attachment error: {str(e)}")
        return jsonify({"error": "Failed to delete attachment"}), 500


@files_bp.route('/uploads/<path:filename>', methods=['GET'])
def serve_file(filename):
    """
    Serve uploaded files securely.
    Note: This endpoint does NOT require JWT for simplicity in development.
    In production, you might want to add authentication.
    """
    upload_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    
    # Security: Prevent directory traversal (send_from_directory handles this)
    try:
        return send_from_directory(upload_folder, filename)
    except FileNotFoundError:
        return jsonify({"error": "File not found"}), 404


@files_bp.route('/uploads/thumbnails/<path:filename>', methods=['GET'])
def serve_thumbnail(filename):
    """
    Serve thumbnail files.
    """
    upload_folder = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    thumbnail_folder = os.path.join(upload_folder, 'thumbnails')
    
    try:
        return send_from_directory(thumbnail_folder, filename)
    except FileNotFoundError:
        return jsonify({"error": "Thumbnail not found"}), 404