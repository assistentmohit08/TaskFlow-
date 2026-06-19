"""
Authentication Blueprint - Register, Login, Refresh, Logout.
Uses Flask-JWT-Extended and Werkzeug security.
"""
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity, get_jwt,
    set_access_cookies, set_refresh_cookies, unset_jwt_cookies
)
from datetime import datetime
import re

# Import models and database
from app.extensions import db
from app.models.user import User
from app.models.blocklist import TokenBlocklist

# Create the blueprint
auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')

# ----- Helper Functions (internal) -----

def is_valid_email(email):
    """Simple email format validation using regex."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

@auth_bp.errorhandler(422)
def handle_validation_error(error):
    """Custom handler for validation errors (like missing JSON)."""
    return jsonify({"error": "Validation error", "message": str(error)}), 422

# ----- Public Endpoints (No JWT required) -----

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    User Registration.
    Expected JSON: { "email": "user@example.com", "name": "John", "password": "secret" }
    Returns: User details + 201 Created.
    """
    # 1. Check if request contains JSON
    if not request.is_json:
        return jsonify({"error": "Missing JSON in request"}), 400
    
    data = request.get_json()
    
    # 2. Validate required fields
    required_fields = ['email', 'name', 'password']
    for field in required_fields:
        if field not in data or not data[field].strip():
            return jsonify({"error": f"Missing required field: {field}"}), 400
    
    email = data['email'].strip().lower()
    name = data['name'].strip()
    password = data['password']
    
    # 3. Validate email format
    if not is_valid_email(email):
        return jsonify({"error": "Invalid email format"}), 400
    
    # 4. Validate password strength (minimum 6 characters)
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    
    # 5. Check if user already exists
    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return jsonify({"error": "User with this email already exists"}), 409  # Conflict
    
    # 6. Create new user
    try:
        new_user = User(email=email, name=name)
        new_user.set_password(password)  # Hash the password
        db.session.add(new_user)
        db.session.commit()
        
        # 7. Return success response (excluding sensitive data)
        return jsonify({
            "message": "User registered successfully",
            "user": new_user.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Registration error: {str(e)}")
        return jsonify({"error": "Internal server error during registration"}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    User Login.
    Expected JSON: { "email": "user@example.com", "password": "secret" }
    Returns: Access Token, Refresh Token, User details.
    """
    # 1. Check if request contains JSON
    if not request.is_json:
        return jsonify({"error": "Missing JSON in request"}), 400
    
    data = request.get_json()
    
    # 2. Validate required fields
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400
    
    # 3. Find user by email
    user = User.query.filter_by(email=email).first()
    
    # 4. Check password (using Werkzeug's check_password_hash)
    if not user or not user.check_password(password):
        # Use generic message to prevent user enumeration (security best practice)
        return jsonify({"error": "Invalid email or password"}), 401
    
        # ---------- DEBUG: Print secret used for token creation ----------
    print("🔑 Creating tokens using JWT_SECRET_KEY:")
    print(f"   {repr(current_app.config['JWT_SECRET_KEY'])}")
    # -----------------------------------------------------------------


    # 5. Generate JWT tokens
    # Cast user.id to string to comply with PyJWT 2.10+ requirement that the 'sub' claim must be a string.
    access_token = create_access_token(identity=str(user.id))
    refresh_token = create_refresh_token(identity=str(user.id))
    
    # 6. Return tokens + user data
    return jsonify({
        "message": "Login successful",
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": user.to_dict()
    }), 200


# ----- Protected Endpoints (JWT required) -----

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)  # Only refresh tokens are accepted here
def refresh():
    """
    Get a new Access Token using a valid Refresh Token.
    Headers: Authorization: Bearer <refresh_token>
    Returns: New Access Token.
    """
    # Get the current user's identity from the refresh token
    current_user_id = get_jwt_identity()
    
    # Check if this refresh token is blacklisted (optional but recommended)
    # We'll implement this in the @jwt.token_in_blocklist_loader callback later
    # For now, just create a new access token
    # Cast identity to string to comply with PyJWT 2.10+ requirement that the 'sub' claim must be a string.
    new_access_token = create_access_token(identity=str(current_user_id))
    
    return jsonify({
        "access_token": new_access_token
    }), 200


@auth_bp.route('/logout', methods=['DELETE'])
@jwt_required()  # Access token required
def logout():
    """
    Logout user - revokes the current token (adds to blocklist).
    Headers: Authorization: Bearer <access_token>
    Returns: Success message.
    """
    # Get the JWT data (JTI = JWT ID, unique per token)
    jti = get_jwt()['jti']  # Unique identifier for this token
    token_type = get_jwt()['type']  # 'access' or 'refresh'
    user_id = get_jwt_identity()
    try:
        user_id = int(user_id) if user_id is not None else None
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid token identity format"}), 400
    
    # Add token to blocklist
    try:
        blocklist_entry = TokenBlocklist(
            jti=jti,
            token_type=token_type,
            user_id=user_id
        )
        db.session.add(blocklist_entry)
        db.session.commit()
        
        return jsonify({"message": "Successfully logged out"}), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Logout error: {str(e)}")
        return jsonify({"error": "Could not logout"}), 500


# ----- User Info (optional extra) -----

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """
    Get the currently logged-in user's profile.
    Headers: Authorization: Bearer <access_token>
    Returns: User details.
    """
    user_id = get_jwt_identity()
    
    # Safely cast user_id to integer since the primary key of User is an Integer.
    # If get_jwt_identity() returns a string or None, casting prevents database lookup errors.
    try:
        user_id = int(user_id) if user_id is not None else None
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid token identity format"}), 400

    if not user_id:
        return jsonify({"error": "User identity not found in token"}), 401

    # Use modern SQLAlchemy 2.0 / Flask-SQLAlchemy 3.x session.get() 
    # instead of the legacy and deprecated User.query.get()
    user = db.session.get(User, user_id)
    
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    return jsonify(user.to_dict()), 200