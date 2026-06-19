from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_marshmallow import Marshmallow
from flask_cors import CORS
from flask import current_app, jsonify
from flask_socketio import SocketIO
from flask_mail import Mail
from celery import Celery


db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
ma = Marshmallow()
cors = CORS()
socketio = SocketIO()
mail = Mail()
celery = Celery(__name__, broker='redis://localhost:6379/0')


# -------- Identity Loader (for PyJWT 2.10+ compatibility) --------
@jwt.user_identity_loader
def user_identity_lookup(user_id):
    """
    Convert the user identity to a string before storing in JWT.
    Enforces PyJWT 2.10+ requirement that the 'sub' claim (subject) must be a string.
    """
    return str(user_id) if user_id is not None else None
# -------- Blocklist Check (with logging) --------
@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):
    try:
        from app.models.blocklist import TokenBlocklist
        jti = jwt_payload['jti']
        token = TokenBlocklist.query.filter_by(jti=jti).first()
        if token:
            current_app.logger.info(f"Token {jti} is revoked")
            return True
        return False
    except Exception as e:
        current_app.logger.error(f"Blocklist check CRASHED: {e}")
        return False   # Allow if DB fails

# -------- JWT Error Handlers (with logging) --------
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    current_app.logger.warning("Expired token used")
    return {"error": "Token has expired"}, 401

@jwt.invalid_token_loader
def invalid_token_callback(error):
    current_app.logger.error(f"Invalid token: {error}")
    return {"error": f"Invalid token: {error}"}, 401

@jwt.unauthorized_loader
def missing_token_callback(error):
    current_app.logger.warning("Missing token")
    return {"error": "Authorization token is missing"}, 401

@jwt.revoked_token_loader
def revoked_token_callback(jwt_header, jwt_payload):
    return {"error": "Token has been revoked"}, 401

# -------- Additional: Decode token for debugging (optional) --------
# We can also add a custom decorator to print token info, but not needed now.