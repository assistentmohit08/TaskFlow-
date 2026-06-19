"""
User Model - Represents a registered user in the system.
"""
from datetime import datetime
from app.extensions import db
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model):
    """User table schema."""
    __tablename__ = 'users'
    
    # Primary Key
    id = db.Column(db.Integer, primary_key=True)
    
    # Unique email - used for login
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    
    # Display name
    name = db.Column(db.String(100), nullable=False)
    
    # Hashed password (never store plain text)
    password_hash = db.Column(db.String(256), nullable=False)
    
    # Timestamp when user registered
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # ---- Relationships (define backrefs for easy access) ----
    
    # Projects where this user is the OWNER (one-to-many)
    # back_populates = "owner" in Project model
    owned_projects = db.relationship('Project', back_populates='owner', lazy='dynamic')
    
    # Projects where this user is a MEMBER (many-to-many via ProjectMember)
    # secondary = the association table
    # back_populates = "members" in Project model
    member_projects = db.relationship(
        'Project',
        secondary='project_members',  # name of the association table
        back_populates='members',
        lazy='dynamic'
    )
    
    # Tasks ASSIGNED to this user (one-to-many)
    assigned_tasks = db.relationship('Task', back_populates='assignee', lazy='dynamic')
    
    # Files UPLOADED by this user (one-to-many)
    uploaded_files = db.relationship('FileAttachment', back_populates='uploader', lazy='dynamic')
    
    # ----- Helper Methods -----
    
    def set_password(self, plain_password):
        """Hash the password and store it."""
        self.password_hash = generate_password_hash(plain_password)
    
    def check_password(self, plain_password):
        """Verify the given plain password against the stored hash."""
        return check_password_hash(self.password_hash, plain_password)
    
    def to_dict(self):
        """Convert user object to dictionary (for JSON responses)."""
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<User {self.email}>'