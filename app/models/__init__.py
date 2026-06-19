"""
Models Package - Import all models so SQLAlchemy knows about them.
"""
from app.models.user import User
from app.models.project import Project, project_members  # we need project_members for migrations
from app.models.task import Task
from app.models.attachment import FileAttachment
from app.models.blocklist import TokenBlocklist  
from app.models.message import Message
# We don't need to import ProjectMember explicitly because it's defined inside project.py
# but SQLAlchemy will discover it via the relationship.