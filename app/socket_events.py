from flask import request, session
from flask_socketio import emit, join_room, disconnect
from flask_jwt_extended import decode_token
from app.extensions import db, socketio
from app.models.message import Message
from app.models.user import User
from app.models.project import Project
from app.models.blocklist import TokenBlocklist

@socketio.on('connect')
def handle_connect():
    # Get token and project_id from query string
    token = request.args.get('token')
    project_id = request.args.get('project_id')

    if not token or not project_id:
        emit('error', {'message': 'Missing token or project_id'})
        disconnect()
        return

    try:
        decoded = decode_token(token)
        user_id = decoded['sub']
        # check blacklist
        if TokenBlocklist.query.filter_by(jti=decoded['jti']).first():
            emit('error', {'message': 'Token revoked'})
            disconnect()
            return
        user = User.query.get(user_id)
        if not user:
            emit('error', {'message': 'User not found'})
            disconnect()
            return
        project = Project.query.get(int(project_id))
        if not project or not project.is_member(user.id):
            emit('error', {'message': 'Not a member of this project'})
            disconnect()
            return
    except Exception as e:
        emit('error', {'message': f'Auth failed: {str(e)}'})
        disconnect()
        return

    # Store user identity and project in connection session
    session['user_id'] = user.id
    session['project_id'] = int(project_id)

    # Join the project room
    room = f'project_{project_id}'
    join_room(room)
    emit('connected', {'message': f'Joined project {project_id}', 'user': user.to_dict()})

@socketio.on('send_message')
def handle_send_message(data):
    user_id = session.get('user_id')
    project_id = session.get('project_id')
    
    if not user_id or not project_id:
        emit('error', {'message': 'Unauthorized session'})
        return

    content = data.get('content', '').strip()
    if not content:
        emit('error', {'message': 'Empty message'})
        return

    user = User.query.get(user_id)
    if not user:
        emit('error', {'message': 'User not found'})
        return

    # save to DB
    msg = Message(content=content, project_id=project_id, user_id=user.id)
    db.session.add(msg)
    db.session.commit()

    # broadcast
    room = f'project_{project_id}'
    emit('new_message', {
        'id': msg.id,
        'content': msg.content,
        'user': user.to_dict(),
        'created_at': msg.created_at.isoformat()
    }, room=room, include_self=True)

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')