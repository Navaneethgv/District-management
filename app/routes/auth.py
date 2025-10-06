from flask import Blueprint, render_template, redirect, url_for, flash, request, make_response, render_template_string
from flask_login import login_user, logout_user, login_required, current_user
from app.models.models import User, AuditLog
from app import db
from datetime import datetime
import pytz

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/test')
def test():
    return '<h1>Test Route Working</h1>'

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = request.form.get('remember', False) == 'on'
        
        if not email or not password:
            flash('Please enter both email and password.', 'danger')
            return render_template('auth/login.html')
        
        # Find user by email
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            if not user.is_active:
                flash('Your account is inactive. Please contact an administrator.', 'danger')
                return render_template('auth/login.html')
                
            login_user(user, remember=remember)
            
            # Store time in UTC for consistency
            user.last_login = datetime.utcnow()
            
            db.session.add(AuditLog(
                user_id=user.id, 
                action='login',
                details=f'User {user.username} ({user.role}) logged in successfully',
                timestamp=datetime.utcnow()
            ))
            db.session.commit()
            
            # Clear any leftover flash messages
            from flask import session
            session.pop('_flashes', None)

            # Redirect to unified dashboard only on successful login
            flash('Successfully logged in!', 'success')
            return redirect(url_for('dashboard.index'))
        
        flash('Invalid email or password. Please try again.', 'danger')
        return render_template('auth/login.html')
    
    return render_template('auth/login.html')
@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        email = request.form.get('email')
        
        if not username or not password or not email:
            flash('Username, email and password are required.', 'danger')
            return render_template('auth/register.html')
            
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return render_template('auth/register.html')
            
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('auth/register.html')
            
        user = User(
            username=username,
            email=email,
            role='data_operator'  # Default role for new registrations
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Account created successfully. Please log in.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html')

@bp.route('/logout')
@login_required
def logout():
    db.session.add(AuditLog(
        user_id=current_user.id, 
        action='logout',
        details=f'User {current_user.username} ({current_user.role}) logged out',
        timestamp=datetime.utcnow()
    ))
    db.session.commit()
    logout_user()
    return redirect(url_for('auth.login'))

@bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        if user:
            from app.utils.email import send_email
            token = user.get_reset_token() if hasattr(user, 'get_reset_token') else 'dummy-token'
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            subject = 'Password Reset Request'
            body = f'Click the link to reset your password: {reset_url}'
            send_email(user.email, subject, body)
            flash('Password reset instructions have been sent to your email', 'info')
            return redirect(url_for('auth.login'))
        flash('Email address not found', 'danger')
    return render_template('auth/forgot_password.html')
