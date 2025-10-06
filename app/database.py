"""
Database module - contains the SQLAlchemy instance and other database-related components
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_mail import Mail

# Initialize Flask extensions
db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
mail = Mail()

# Configure Flask-Login
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'

__all__ = ['db', 'login_manager', 'migrate', 'mail']
