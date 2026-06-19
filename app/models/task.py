"""
Task Model - Represents a single task inside a project.
"""
from datetime import datetime
from app.extensions import db

class Task(db.Model):
    """Task table schema."""
    __tablename__ = 'tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    
    # Task status - using ENUM for strict values
    status = db.Column(
        db.Enum('todo', 'in_progress', 'done', name='task_status'),
        default='todo',
        nullable=False
    )
    
    due_date = db.Column(db.DateTime, nullable=True)  # Optional deadline
    
    # Foreign Keys
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Can be unassigned
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # ---- Relationships ----
    
    # Project this task belongs to
    project = db.relationship('Project', back_populates='tasks')
    
    # User assigned to this task (assignee)
    assignee = db.relationship('User', back_populates='assigned_tasks')
    
    # Files attached to this task (one-to-many)
    attachments = db.relationship('FileAttachment', back_populates='task', lazy='dynamic', cascade='all, delete-orphan')
    
    # ----- Helper Methods -----
    
    def to_dict(self, include_attachments=False):
        """Convert task to dictionary."""
        data = {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'project_id': self.project_id,
            'assignee_id': self.assignee_id,
            'assignee': self.assignee.to_dict() if self.assignee else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        if include_attachments:
            data['attachments'] = [att.to_dict() for att in self.attachments.all()]
        return data
    
    def __repr__(self):
        return f'<Task {self.title}>'