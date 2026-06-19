"""
Token Blocklist Model - Stores revoked JWT tokens (for logout).
"""
from datetime import datetime
from app.extensions import db

class TokenBlocklist(db.Model):
    """Table to store revoked JWT tokens."""
    __tablename__ = 'token_blocklist'
    
    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(36), nullable=False, unique=True, index=True)  # JWT ID (unique identifier)
    token_type = db.Column(db.String(10), nullable=False)  # 'access' or 'refresh'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    revoked_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship to User (optional)
    user = db.relationship('User', backref='revoked_tokens')
    
    def __repr__(self):
        return f'<Blocked Token {self.jti}>'