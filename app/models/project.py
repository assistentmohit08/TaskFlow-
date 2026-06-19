"""
Project Model - Represents a workspace/team project.
"""
from datetime import datetime
from app.extensions import db

# Association Table for many-to-many relationship between User and Project
# This is NOT a model class, just a raw table used by SQLAlchemy
project_members = db.Table(
    'project_members',
    db.Column('project_id', db.Integer, db.ForeignKey('projects.id'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('joined_at', db.DateTime, default=datetime.utcnow)
)

class Project(db.Model):
    """Project table schema."""
    __tablename__ = 'projects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)  # Optional description
    
    # Foreign Key: who created this project (the owner)
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # ---- Relationships ----
    
    # Owner (one User) - back_populates = "owned_projects" in User model
    owner = db.relationship('User', back_populates='owned_projects')
    
    # Members (many Users) - via the association table
    # back_populates = "member_projects" in User model
    members = db.relationship(
        'User',
        secondary='project_members',
        back_populates='member_projects',
        lazy='dynamic'
    )
    
    # Tasks inside this project (one-to-many)
    # back_populates = "project" in Task model
    tasks = db.relationship('Task', back_populates='project', lazy='dynamic', cascade='all, delete-orphan')
    
    # ----- Helper Methods -----
    
    def is_member(self, user_id):
        """Check if a user is a member of this project."""
        try:
            user_id = int(user_id) if user_id is not None else None
        except (ValueError, TypeError):
            return False
        return self.members.filter_by(id=user_id).first() is not None
    
    def is_owner(self, user_id):
        """Check if a user is the owner of this project."""
        try:
            user_id = int(user_id) if user_id is not None else None
        except (ValueError, TypeError):
            return False
        return self.owner_id == user_id
    
    def to_dict(self, include_members=False):
        """Convert project to dictionary."""
        data = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'owner_id': self.owner_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'owner': self.owner.to_dict() if self.owner else None
        }
        if include_members:
            data['members'] = [user.to_dict() for user in self.members.all()]
        return data
    
    def __repr__(self):
        return f'<Project {self.name}>'