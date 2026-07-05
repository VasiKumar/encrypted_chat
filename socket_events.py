"""
socket_events.py
----------------
Flask-SocketIO event handlers powering real-time features:
    - connect/disconnect      -> online/offline presence broadcasting
    - join                    -> user joins their personal room (for private delivery)
    - send_message            -> encrypt + persist + deliver a message in real time
    - typing / stop_typing    -> typing indicator between two users

Design:
    Each logged-in user joins a Socket.IO "room" named after their own user ID
    (as a string). To send a private message to user X, the server emits directly
    to room str(X). This gives true one-to-one delivery without broadcasting to everyone.
"""

from datetime import datetime

from flask_login import current_user
from flask_socketio import emit, join_room, leave_room

from database import db
from encryption import encrypt_message, decrypt_message
from models import Message, User

# Tracks how many active socket connections each user currently has open,
# since one user might have multiple tabs/devices open at once.
# Structure: { user_id (int): connection_count (int) }
active_connections = {}


def register_socket_events(socketio):
    """Attach all Socket.IO event handlers to the given SocketIO instance."""

    @socketio.on("connect")
    def handle_connect():
        """When a client connects, mark the user online and join their private room."""
        if not current_user.is_authenticated:
            return False  # reject unauthenticated socket connections

        user_id = current_user.id
        active_connections[user_id] = active_connections.get(user_id, 0) + 1

        join_room(str(user_id))

        # Only broadcast "online" the first time (avoid spamming on multi-tab)
        if active_connections[user_id] == 1:
            current_user.is_online = True
            current_user.last_seen = datetime.utcnow()
            db.session.commit()

            emit(
                "user_status_changed",
                {"user_id": user_id, "username": current_user.username, "is_online": True},
                broadcast=True,
            )

    @socketio.on("disconnect")
    def handle_disconnect():
        """When a client disconnects, mark offline only if no other tabs remain open."""
        if not current_user.is_authenticated:
            return

        user_id = current_user.id
        if user_id in active_connections:
            active_connections[user_id] -= 1
            if active_connections[user_id] <= 0:
                del active_connections[user_id]

                current_user.is_online = False
                current_user.last_seen = datetime.utcnow()
                db.session.commit()

                emit(
                    "user_status_changed",
                    {"user_id": user_id, "username": current_user.username, "is_online": False},
                    broadcast=True,
                )

        leave_room(str(user_id))

    @socketio.on("join")
    def handle_join(data):
        """
        Explicit join event sent by the client when opening a chat window,
        confirming the user's presence room membership.
        """
        if not current_user.is_authenticated:
            return
        join_room(str(current_user.id))
        emit("joined", {"user_id": current_user.id}, room=str(current_user.id))

    @socketio.on("send_message")
    def handle_send_message(data):
        """
        Receive a plaintext message from the sender's browser, encrypt it with AES,
        persist the ciphertext to the database, and emit the (plaintext, for display
        purposes only) message to both the sender's and receiver's private rooms.

        Expected `data`:
            {
                "receiver_id": int,
                "message": str
            }
        """
        if not current_user.is_authenticated:
            emit("error", {"message": "Not authenticated."})
            return

        receiver_id = data.get("receiver_id")
        plaintext_message = (data.get("message") or "").strip()

        if not receiver_id or not plaintext_message:
            emit("error", {"message": "Invalid message data."})
            return

        receiver = User.query.get(receiver_id)
        if not receiver:
            emit("error", {"message": "Recipient not found."})
            return

        # Basic length guard to prevent abuse / huge payloads
        if len(plaintext_message) > 5000:
            emit("error", {"message": "Message too long (max 5000 characters)."})
            return

        # --- AES Encryption step ---
        ciphertext = encrypt_message(plaintext_message)

        # Store ONLY the ciphertext in the database - never the plaintext
        new_message = Message(
            sender_id=current_user.id,
            receiver_id=receiver_id,
            encrypted_message=ciphertext,
        )
        db.session.add(new_message)
        db.session.commit()

        payload = {
            "id": new_message.id,
            "sender_id": current_user.id,
            "sender_username": current_user.username,
            "receiver_id": receiver_id,
            "message": plaintext_message,  # sent in-flight over the authenticated socket only
            "timestamp": new_message.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
        }

        # Deliver to the receiver's private room (real-time push)
        emit("receive_message", payload, room=str(receiver_id))
        # Echo back to the sender's own room so all of the sender's open tabs sync
        emit("receive_message", payload, room=str(current_user.id))

    @socketio.on("typing")
    def handle_typing(data):
        """Notify the receiver that the sender is currently typing."""
        if not current_user.is_authenticated:
            return
        receiver_id = data.get("receiver_id")
        if receiver_id:
            emit(
                "typing",
                {"user_id": current_user.id, "username": current_user.username},
                room=str(receiver_id),
            )

    @socketio.on("stop_typing")
    def handle_stop_typing(data):
        """Notify the receiver that the sender has stopped typing."""
        if not current_user.is_authenticated:
            return
        receiver_id = data.get("receiver_id")
        if receiver_id:
            emit(
                "stop_typing",
                {"user_id": current_user.id, "username": current_user.username},
                room=str(receiver_id),
            )
