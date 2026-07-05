"""
database.py
-----------
Holds the single shared SQLAlchemy instance.
Kept in its own module so models.py and app.py can both import `db`
without causing circular imports.
"""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
