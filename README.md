# CipherLink — Encrypted Chat System

A production-quality, real-time, one-to-one encrypted chat application built with **Flask**,
**Flask-SocketIO**, **SQLAlchemy**, and **AES-256** message encryption. Features a dark
cybersecurity-themed UI with glassmorphism cards, a live animated cipher-stream background,
and full authentication.

---

## ✨ Features

- **Authentication**: Register, login, logout, hashed passwords (Werkzeug/scrypt), session management (Flask-Login)
- **Real-time one-to-one chat** via Flask-SocketIO (WebSocket, private rooms per user)
- **AES-256-CBC encryption**: every message is encrypted before it touches the database — the server **never stores plaintext**. Decryption happens only when displaying messages to the two participants.
- **Online/offline presence**, live-updating typing indicator, message timestamps, auto-scroll, chat history
- **Dashboard**: profile card, searchable user directory, recent chats, online users list
- **Security**: CSRF protection (Flask-WTF), SQL-injection-safe queries (SQLAlchemy ORM), XSS-safe rendering (Jinja2 auto-escaping + client-side escaping), server-side input validation
- **Responsive UI**: Bootstrap 5 + custom dark/cyan glassmorphism theme, mobile-friendly

---

## 🗂 Project Structure

```
encrypted_chat/
│
├── app.py                # App factory & entry point (run this)
├── config.py              # App configuration (secret key, DB URI, AES key)
├── database.py             # Shared SQLAlchemy `db` instance
├── models.py                # User & Message models
├── forms.py                  # Flask-WTF forms (Register/Login/Message) w/ CSRF
├── encryption.py               # AES-256-CBC encrypt/decrypt functions
├── routes.py                     # All HTTP routes (auth, dashboard, chat, API)
├── socket_events.py                # Socket.IO real-time event handlers
├── requirements.txt
├── README.md
│
├── templates/
│   ├── base.html            # Shared layout, navbar, flash messages, canvas bg
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   └── chat.html
│
└── static/
    ├── css/
    │   └── style.css        # Cybersecurity glassmorphism theme
    ├── js/
    │   ├── cipher-bg.js      # Animated canvas cipher-stream background
    │   └── chat.js           # Socket.IO client logic for the chat window
    ├── images/
    └── icons/
```

(`database.db` is created automatically on first run — it is not included in the repo.)

---

## 🔐 How the Encryption Works

```
User types message
      ↓
Browser sends plaintext over the authenticated Socket.IO connection
      ↓
Server (socket_events.py) calls encryption.encrypt_message()
      ↓
AES-256-CBC encrypts the text with a random IV per message
      ↓
Only base64(IV + ciphertext) is saved to the `messages.encrypted_message` column
      ↓
When a user opens a chat, routes.py calls encryption.decrypt_message()
      ↓
Plaintext is produced only in server memory, only for the two participants,
only at display time — and sent to their browser over the session's connection.
```

The AES key lives in `config.py` (`AES_SECRET_KEY`), configurable via the
`AES_SECRET_KEY` environment variable. **Change this before any real deployment.**

---

## 🚀 Installation & Setup

### 1. Prerequisites
- Python 3.9+
- pip

### 2. Clone / copy the project, then create a virtual environment

```bash
cd encrypted_chat
python3 -m venv venv

# Activate it:
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. (Optional but recommended) Set environment variables

```bash
export SECRET_KEY="your-own-random-secret-key"
export AES_SECRET_KEY="a-32-character-long-secret-key!"   # exactly 32 bytes recommended
```

On Windows (PowerShell):
```powershell
$env:SECRET_KEY="your-own-random-secret-key"
$env:AES_SECRET_KEY="a-32-character-long-secret-key!"
```

If you skip this step, safe development defaults from `config.py` are used —
fine for local testing, **not** for production.

### 5. Run the app

```bash
python app.py
```

The database (`database.db`) and all tables are created automatically on first run.

### 6. Open in your browser

```
http://127.0.0.1:5000
```

To test real-time chat, open two browser windows (or one normal + one incognito),
register two different accounts, and start chatting between them.

---

## 🧪 Quick Manual Test Checklist

1. Register user **alice** and user **bob** (two separate browser sessions).
2. Log in as alice → Dashboard should list bob under "All Users".
3. Click bob → opens `/chat/<bob_id>` → send a message.
4. Log in as bob in the other session → open chat with alice → message appears in real time.
5. Watch the typing indicator appear while the other user types.
6. Check `database.db` directly (e.g. with `sqlite3 database.db "SELECT encrypted_message FROM messages;"`) — you'll see only base64 ciphertext, never plaintext.

---

## 🛡 Security Notes

- Passwords: hashed with Werkzeug's `generate_password_hash` (scrypt-based), never stored or logged in plaintext.
- CSRF: every form includes a CSRF token via `form.hidden_tag()` (Flask-WTF / CSRFProtect).
- SQL Injection: all queries use the SQLAlchemy ORM with parameter binding — no raw string-concatenated SQL anywhere.
- XSS: Jinja2 auto-escapes all template output by default; `chat.js` additionally escapes message text on the client before inserting it into the DOM.
- Messages: AES-256-CBC with a fresh random IV per message; database only ever contains ciphertext.

For production deployment, additionally consider: serving over HTTPS, setting `SESSION_COOKIE_SECURE = True`, using a production WSGI/ASGI server (e.g. gunicorn + eventlet) instead of the Flask dev server, and storing secrets in a proper secrets manager rather than environment variables.

---

## 📦 requirements.txt

```
Flask==3.0.3
Flask-SQLAlchemy==3.1.1
Flask-Login==0.6.3
Flask-SocketIO==5.3.6
Flask-WTF==1.2.1
WTForms==3.1.2
Werkzeug==3.0.3
cryptography==42.0.8
python-socketio==5.11.2
python-engineio==4.9.0
email-validator==2.1.1
```

---

## License

This project is provided as-is for educational and demonstration purposes.
