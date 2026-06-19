"""
Entry point to run the Flask development server.
Usage: flask run  OR  python run.py
"""
from dotenv import load_dotenv
load_dotenv()

from app import create_app
from app.extensions import socketio

app = create_app('app.config.DevelopmentConfig')

if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)