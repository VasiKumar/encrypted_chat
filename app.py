"""
app.py
------
Application factory + entry point for the Encrypted Chat System.

Run with:
    python app.py

This starts the Flask development server with Socket.IO support (via eventlet/threading).
"""

from flask import Flask
from flask_login import LoginManager
from flask_socketio import SocketIO
from flask_wtf.csrf import CSRFProtect

from config import Config
from database import db

# ---------------------------------------------------------------------------
# Extension instances (created here, initialized inside create_app)
# ---------------------------------------------------------------------------
login_manager = LoginManager()
csrf = CSRFProtect()
socketio = SocketIO()


def create_app():
    """Application factory: builds and configures the Flask app instance."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # --- Initialize extensions ---
    db.init_app(app)
    csrf.init_app(app)

    login_manager.init_app(app)
    login_manager.login_view = "main.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"

    # Socket.IO: using the standard threading async mode for maximum compatibility
    # (no extra native dependencies required beyond what's in requirements.txt).
    socketio.init_app(app, cors_allowed_origins="*", async_mode="threading")

    # --- Import models so SQLAlchemy is aware of them before create_all() ---
    from models import User  # noqa: F401

    @login_manager.user_loader
    def load_user(user_id):
        """Flask-Login callback: reload a user object from the session's user_id."""
        return User.query.get(int(user_id))

    # --- Register blueprints (routes) ---
    from routes import main_bp
    app.register_blueprint(main_bp)

    # --- Register Socket.IO event handlers ---
    from socket_events import register_socket_events
    register_socket_events(socketio)

    # --- Create database tables if they don't exist yet ---
    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    # host=0.0.0.0 allows access from other devices on the same network (e.g. for mobile testing)
    socketio.run(app, host="0.0.0.0", port=5000, debug=True)
