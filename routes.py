"""
routes.py
---------
All HTTP routes for the Encrypted Chat System:
    - Register / Login / Logout
    - Dashboard (profile, user list, recent chats, online users)
    - Chat view (one-to-one conversation with a specific user)
    - Search users
    - REST API endpoint to fetch decrypted chat history (for the chat window JS)

Security notes:
    - Passwords are hashed via Werkzeug (never stored in plaintext).
    - All forms use Flask-WTF -> automatic CSRF protection.
    - SQLAlchemy ORM is used everywhere -> parameterized queries, no raw SQL -> no SQL injection.
    - Jinja2 auto-escaping (default) prevents XSS in rendered templates.
    - Messages are decrypted only at display-time, only for participants of that conversation.
"""

from datetime import datetime

from flask import Blueprint, jsonify, redirect, render_template, request, url_for, flash
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_, and_, desc

from database import db
from encryption import decrypt_message, encrypt_message
from forms import LoginForm, MessageForm, RegisterForm
from models import Message, User

main_bp = Blueprint("main", __name__)


# ---------------------------------------------------------------------------
# Public routes
# ---------------------------------------------------------------------------

@main_bp.route("/")
def index():
    """Landing route - redirect to dashboard if logged in, else to login page."""
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("main.login"))


@main_bp.route("/register", methods=["GET", "POST"])
def register():
    """User registration with hashed password storage."""
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = RegisterForm()

    if form.validate_on_submit():
        username = form.username.data.strip()
        email = form.email.data.strip().lower()
        password = form.password.data

        # Uniqueness checks (SQLAlchemy ORM -> safe from SQL injection)
        existing_user = User.query.filter(
            or_(User.username == username, User.email == email)
        ).first()

        if existing_user:
            flash("A user with that username or email already exists.", "danger")
            return render_template("register.html", form=form)

        new_user = User(username=username, email=email)
        new_user.set_password(password)  # Werkzeug hashing happens here

        db.session.add(new_user)
        db.session.commit()

        flash("Account created successfully! Please sign in.", "success")
        return redirect(url_for("main.login"))

    return render_template("register.html", form=form)


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    """User login with Flask-Login session management."""
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = LoginForm()

    if form.validate_on_submit():
        username = form.username.data.strip()
        password = form.password.data

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user, remember=True)
            user.is_online = True
            user.last_seen = datetime.utcnow()
            db.session.commit()
            flash(f"Welcome back, {user.username}!", "success")

            next_page = request.args.get("next")
            return redirect(next_page or url_for("main.dashboard"))
        else:
            flash("Invalid username or password.", "danger")

    return render_template("login.html", form=form)


@main_bp.route("/logout")
@login_required
def logout():
    """Log the user out and mark them offline."""
    current_user.is_online = False
    current_user.last_seen = datetime.utcnow()
    db.session.commit()

    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.login"))


# ---------------------------------------------------------------------------
# Authenticated routes
# ---------------------------------------------------------------------------

@main_bp.route("/dashboard")
@login_required
def dashboard():
    """
    Main dashboard showing:
        - Current user's profile
        - All other registered users (searchable client-side)
        - Recent chats (most recent conversation partners)
        - Online users
    """
    all_users = User.query.filter(User.id != current_user.id).order_by(User.username).all()

    # Determine recent chat partners: anyone the current user has sent to or received from,
    # ordered by the most recent message timestamp.
    sent_partner_ids = db.session.query(Message.receiver_id).filter(
        Message.sender_id == current_user.id
    )
    received_partner_ids = db.session.query(Message.sender_id).filter(
        Message.receiver_id == current_user.id
    )

    recent_messages = (
        Message.query.filter(
            or_(
                Message.sender_id == current_user.id,
                Message.receiver_id == current_user.id,
            )
        )
        .order_by(desc(Message.timestamp))
        .all()
    )

    seen_partner_ids = []
    recent_chats = []
    for msg in recent_messages:
        partner_id = msg.receiver_id if msg.sender_id == current_user.id else msg.sender_id
        if partner_id not in seen_partner_ids:
            seen_partner_ids.append(partner_id)
            partner = User.query.get(partner_id)
            if partner:
                recent_chats.append({
                    "user": partner,
                    "last_message": decrypt_message(msg.encrypted_message),
                    "timestamp": msg.timestamp,
                })
        if len(recent_chats) >= 10:
            break

    online_users = [u for u in all_users if u.is_online]

    return render_template(
        "dashboard.html",
        all_users=all_users,
        recent_chats=recent_chats,
        online_users=online_users,
    )


@main_bp.route("/chat/<int:user_id>")
@login_required
def chat(user_id):
    """Render the one-to-one chat window with a specific user."""
    other_user = User.query.get_or_404(user_id)

    if other_user.id == current_user.id:
        flash("You cannot chat with yourself.", "warning")
        return redirect(url_for("main.dashboard"))

    form = MessageForm()

    return render_template("chat.html", other_user=other_user, form=form)


@main_bp.route("/api/messages/<int:user_id>")
@login_required
def get_messages(user_id):
    """
    REST API: fetch and decrypt the full chat history between the current user
    and the specified user_id. Only accessible to the two participants.
    Decryption happens here, server-side, right before sending to the client -
    the database itself never holds plaintext.
    """
    other_user = User.query.get_or_404(user_id)

    conversation = (
        Message.query.filter(
            or_(
                and_(Message.sender_id == current_user.id, Message.receiver_id == other_user.id),
                and_(Message.sender_id == other_user.id, Message.receiver_id == current_user.id),
            )
        )
        .order_by(Message.timestamp.asc())
        .all()
    )

    # Mark messages sent TO the current user as read
    unread = [m for m in conversation if m.receiver_id == current_user.id and not m.is_read]
    for m in unread:
        m.is_read = True
    if unread:
        db.session.commit()

    messages_data = [
        {
            "id": msg.id,
            "sender_id": msg.sender_id,
            "receiver_id": msg.receiver_id,
            "message": decrypt_message(msg.encrypted_message),  # decrypt only for display
            "timestamp": msg.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "is_own": msg.sender_id == current_user.id,
        }
        for msg in conversation
    ]

    return jsonify({
        "success": True,
        "messages": messages_data,
        "other_user": other_user.to_dict(),
    })


@main_bp.route("/api/search_users")
@login_required
def search_users():
    """Search for users by username (used by the dashboard search box)."""
    query = request.args.get("q", "").strip()

    if not query:
        users = User.query.filter(User.id != current_user.id).order_by(User.username).all()
    else:
        # SQLAlchemy `ilike` -> safely parameterized, case-insensitive search
        users = (
            User.query.filter(
                User.id != current_user.id,
                User.username.ilike(f"%{query}%"),
            )
            .order_by(User.username)
            .all()
        )

    return jsonify({"success": True, "users": [u.to_dict() for u in users]})


@main_bp.route("/api/online_users")
@login_required
def api_online_users():
    """Return the current list of online users (polled by dashboard JS as a fallback)."""
    online = User.query.filter(User.id != current_user.id, User.is_online == True).all()  # noqa: E712
    return jsonify({"success": True, "users": [u.to_dict() for u in online]})
