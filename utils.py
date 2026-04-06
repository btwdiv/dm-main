from functools import wraps
from flask import flash, redirect, url_for, session
from models import User
from datetime import datetime

def login_required_custom(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please login to access this page.', 'warning')
                return redirect(url_for('login'))
            
            user = User.find_by_id(session['user_id'])
            if not user or user.get('role') not in roles:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def get_user_context():
    if 'user_id' in session:
        user = User.find_by_id(session['user_id'])
        return user
    return None

def format_datetime(dt):
    if dt:
        return dt.strftime('%Y-%m-%d %H:%M')
    return ''

def calculate_performance_trend(scores):
    if len(scores) < 2:
        return 0
    return scores[0] - scores[-1] if scores else 0

def get_skill_categories():
    return ['marksmanship', 'fitness', 'tactics', 'leadership', 'communication']