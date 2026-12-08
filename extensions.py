# extensions.py - shared tools used by every file
from functools import wraps
from flask import flash, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'main.login'


def role_required(role):
    """Only let a logged-in user with this role open the page."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return login_manager.unauthorized()
            if current_user.role != role:
                flash('You are not allowed to open that page.', 'danger')
                return redirect(url_for('main.home'))
            return f(*args, **kwargs)
        return wrapper
    return decorator
