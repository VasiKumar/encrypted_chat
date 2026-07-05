"""
forms.py
--------
Flask-WTF form definitions. Using Flask-WTF gives us:
  - Automatic CSRF token generation/validation
  - Server-side input validation (length, format, required fields)
  - Protection against malformed/malicious input before it ever touches the DB
"""

from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp


class RegisterForm(FlaskForm):
    """Registration form with strict validation on username/email/password."""

    username = StringField(
        "Username",
        validators=[
            DataRequired(message="Username is required."),
            Length(min=3, max=25, message="Username must be 3-25 characters."),
            Regexp(
                r"^[A-Za-z0-9_]+$",
                message="Username may only contain letters, numbers, and underscores.",
            ),
        ],
    )
    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Email is required."),
            Email(message="Enter a valid email address."),
            Length(max=120),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Password is required."),
            Length(min=6, message="Password must be at least 6 characters."),
        ],
    )
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(message="Please confirm your password."),
            EqualTo("password", message="Passwords must match."),
        ],
    )
    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):
    """Login form for existing users."""

    username = StringField("Username", validators=[DataRequired(message="Username is required.")])
    password = PasswordField("Password", validators=[DataRequired(message="Password is required.")])
    submit = SubmitField("Sign In")


class MessageForm(FlaskForm):
    """
    Used only to generate/validate a CSRF token for the chat page's AJAX/Socket.IO
    requests. The actual message text is handled dynamically via JavaScript/Socket.IO,
    but this guarantees a csrf_token() is available in chat.html.
    """

    submit = SubmitField("Send")
