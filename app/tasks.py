"""
Celery tasks – email reminders and other background jobs.
"""
from datetime import datetime, timedelta
from flask import current_app
from flask_mail import Message

from app.extensions import mail, celery
from app.models.task import Task
from app.models.user import User
from app.models.project import Project
from app.extensions import db


@celery.task(name='send_reminder_emails')
def send_reminder_emails():
    """
    Send reminder emails for tasks due tomorrow.
    Queries all tasks with due_date = tomorrow and sends an email to each assignee.
    Returns: Summary of emails sent.
    """
    # Calculate tomorrow's date
    tomorrow = datetime.utcnow().date() + timedelta(days=1)
    
    # Find tasks due tomorrow that are not yet done
    tasks = Task.query.filter(
        Task.due_date.isnot(None),
        db.func.date(Task.due_date) == tomorrow,
        Task.status != 'done'
    ).all()
    
    if not tasks:
        current_app.logger.info("No tasks due tomorrow.")
        return {"sent": 0, "message": "No tasks due tomorrow."}
    
    # Group tasks by assignee
    reminders = {}
    for task in tasks:
        if task.assignee_id:
            user = task.assignee
            if user:
                if user.id not in reminders:
                    reminders[user.id] = {'user': user, 'tasks': []}
                reminders[user.id]['tasks'].append(task)
    
    # Send emails
    sent_count = 0
    for user_id, data in reminders.items():
        user = data['user']
        tasks_list = data['tasks']
        
        # Build email content
        task_list_html = ''.join([
            f"<li><strong>{task.title}</strong> (Project: {task.project.name}, Due: {task.due_date.strftime('%Y-%m-%d')})</li>"
            for task in tasks_list
        ])
        
        subject = f"📋 Task Reminder: {len(tasks_list)} task(s) due tomorrow"
        body = f"""
        <h2>Hello {user.name},</h2>
        <p>You have <strong>{len(tasks_list)} task(s)</strong> due tomorrow:</p>
        <ul>
            {task_list_html}
        </ul>
        <p>Please make sure to complete them on time.</p>
        <p>Cheers,<br>TaskFlow Team</p>
        """
        
        try:
            msg = Message(
                subject=subject,
                recipients=[user.email],
                html=body,
                sender=current_app.config.get('MAIL_DEFAULT_SENDER')
            )
            mail.send(msg)
            sent_count += 1
            current_app.logger.info(f"Reminder sent to {user.email} ({len(tasks_list)} tasks)")
        except Exception as e:
            current_app.logger.error(f"Failed to send email to {user.email}: {str(e)}")
    
    return {
        "sent": sent_count,
        "total_reminders": len(reminders),
        "tasks_reminded": len(tasks)
    }


@celery.task(name='send_test_email')
def send_test_email(recipient_email, subject="Test Email from TaskFlow"):
    """
    Test task to send a simple email.
    """
    try:
        msg = Message(
            subject=subject,
            recipients=[recipient_email],
            body="This is a test email from TaskFlow Celery worker.",
            sender=current_app.config.get('MAIL_DEFAULT_SENDER')
        )
        mail.send(msg)
        return f"Test email sent to {recipient_email}"
    except Exception as e:
        return f"Failed: {str(e)}"

from app.tasks import send_reminder_emails, send_test_email

@tasks_bp.route('/send-reminders', methods=['POST'])
@jwt_required()
def trigger_reminders():
    """
    Manually trigger reminder emails (for testing).
    Only admins can trigger, but we'll allow any authenticated user for now.
    """
    current_user_id = get_jwt_identity()
    # Optional: check if user is admin
    
    # Start Celery task
    result = send_reminder_emails.delay()   # .delay() runs in background
    return jsonify({
        "message": "Reminder emails are being sent in the background.",
        "task_id": result.id
    }), 202


@tasks_bp.route('/send-test-email', methods=['POST'])
@jwt_required()
def trigger_test_email():
    """
    Send a test email to the current user's email.
    """
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    
    result = send_test_email.delay(user.email)
    return jsonify({
        "message": f"Test email is being sent to {user.email}",
        "task_id": result.id
    }), 202