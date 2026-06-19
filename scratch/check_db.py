import os
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.project import Project, project_members

app = create_app('app.config.DevelopmentConfig')

with app.app_context():
    print("--- USERS ---")
    users = User.query.all()
    for u in users:
        print(f"ID: {u.id}, Name: {u.name}, Email: {u.email}")
        
    print("\n--- PROJECTS ---")
    projects = Project.query.all()
    for p in projects:
        print(f"ID: {p.id}, Name: {p.name}, Owner ID: {p.owner_id}")
        
    print("\n--- PROJECT MEMBERS RELATIONSHIP (project_members association table) ---")
    # Query association table directly
    conn = db.session.connection()
    result = conn.execute(db.select(project_members)).fetchall()
    for row in result:
        print(f"Project ID: {row[0]}, User ID: {row[1]}")

    print("\n--- TESTING IS_MEMBER ---")
    for p in projects:
        print(f"Project '{p.name}' (ID: {p.id}):")
        for u in users:
            is_mem = p.is_member(u.id)
            is_own = p.is_owner(u.id)
            print(f"  User {u.name} (ID: {u.id}): is_member={is_mem}, is_owner={is_own}")
