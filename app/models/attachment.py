"""
FileAttachment Model - Represents a file uploaded for a specific task.
"""
from datetime import datetime
from app.extensions import db

class FileAttachment(db.Model):
    """FileAttachment table schema."""
    __tablename__ = 'file_attachments'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Original filename (sanitized)
    filename = db.Column(db.String(255), nullable=False)
    
    # Path where file is stored on disk (relative to UPLOAD_FOLDER)
    file_path = db.Column(db.String(500), nullable=False)
    
    # Foreign Keys
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # ---- Relationships ----
    
    # Task this file belongs to
    task = db.relationship('Task', back_populates='attachments')
    
    # User who uploaded this file
    uploader = db.relationship('User', back_populates='uploaded_files')
    
    # ----- Helper Methods -----
    
    def to_dict(self):
        """Convert file attachment to dictionary."""
        return {
            'id': self.id,
            'filename': self.filename,
            'file_url': f"/api/v1/uploads/{self.file_path}",  # We will serve via this route later
            'uploaded_by': self.uploaded_by,
            'uploader': self.uploader.to_dict() if self.uploader else None,
            'uploaded_at': self.uploaded_at.isoformat() if self.uploaded_at else None
        }
    
    def __repr__(self):
        return f'<FileAttachment {self.filename}>'