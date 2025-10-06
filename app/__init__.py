"""
Main application package
"""
from flask import Flask, session, request, abort, redirect, url_for, render_template, send_from_directory
from flask_login import current_user
from config import Config
import secrets
import os
import logging
from logging.handlers import RotatingFileHandler
from app.database import db, login_manager, migrate, mail

# Export db to be imported from app directly
__all__ = ['create_app', 'db']

# Export db to be imported from app directly
__all__ = ['create_app', 'db']

def create_app():
    """Create and configure the Flask application"""
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Enable debug mode and detailed error reporting
    app.config.update(
        DEBUG=True,
        TESTING=True,
        TEMPLATES_AUTO_RELOAD=True,
        EXPLAIN_TEMPLATE_LOADING=True,
        PRESERVE_CONTEXT_ON_EXCEPTION=True,
        TRAP_HTTP_EXCEPTIONS=True,
        TRAP_BAD_REQUEST_ERRORS=True
    )
    
    # Setup logging
    if not app.debug:
        if not os.path.exists('logs'):
            os.mkdir('logs')
        file_handler = RotatingFileHandler('logs/district.log', maxBytes=10240, backupCount=10)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('District startup')
    
    # Enable full traceback in error pages
    app.config['PROPAGATE_EXCEPTIONS'] = True
    
    # Add favicon route
    @app.route('/favicon.ico')
    def favicon():
        return send_from_directory(
            os.path.join(app.root_path, 'static'),
            'favicon.ico', 
            mimetype='image/vnd.microsoft.icon'
        )

    # Initialize database and extensions
    from app.database import db, login_manager, migrate, mail
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)

    # Register user loader
    from app.models.models import User
    @login_manager.user_loader
    def load_user(id):
        return User.query.get(int(id))

    # Register all blueprints
    with app.app_context():
        from app.routes import auth, admin, dashboard, projects, departments, documents, users, api, project_management, department_admin
        app.register_blueprint(auth.bp)
        app.register_blueprint(admin.bp)
        app.register_blueprint(dashboard.bp)
        app.register_blueprint(projects.bp)
        app.register_blueprint(departments.bp)
        app.register_blueprint(documents.bp)
        app.register_blueprint(users.users)
        app.register_blueprint(api.api)
        app.register_blueprint(project_management.bp)
        app.register_blueprint(department_admin.bp)

    # CSRF protection
    def generate_csrf_token():
        if '_csrf_token' not in session:
            session['_csrf_token'] = secrets.token_hex(16)
        return session['_csrf_token']

    @app.template_global()
    def csrf_token():
        return generate_csrf_token()

    # Add template filter for local time conversion
    @app.template_filter('localtime')
    def localtime_filter(utc_datetime):
        """Convert UTC datetime to local time"""
        if not utc_datetime:
            return 'Unknown time'
        
        try:
            import pytz
            from datetime import datetime
            
            # If datetime is naive, assume it's UTC
            if utc_datetime.tzinfo is None:
                utc_datetime = pytz.utc.localize(utc_datetime)
            
            # Convert to Indian Standard Time (change timezone as needed)
            local_tz = pytz.timezone('Asia/Kolkata')
            local_time = utc_datetime.astimezone(local_tz)
            
            # Format the time
            return local_time.strftime('%B %d, %Y at %I:%M %p IST')
        except Exception as e:
            # Fallback to original formatting
            return utc_datetime.strftime('%B %d, %Y at %I:%M %p UTC') if utc_datetime else 'Unknown time'

    @app.before_request
    def csrf_protect():
        if app.config.get('CSRF_ENABLED', True):
            # Skip CSRF check for certain endpoints
            if request.endpoint in ['auth.login', 'static', None]:
                return
            
            # Only check CSRF for state-changing requests
            if request.method in ['POST', 'PUT', 'DELETE', 'PATCH']:
                session_token = session.get('_csrf_token')
                form_token = request.form.get('csrf_token')
                
                # Generate token if none exists
                if not session_token:
                    session_token = generate_csrf_token()
                
                # Check if tokens match
                if not form_token or session_token != form_token:
                    abort(403)

    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard.index'))
        return redirect(url_for('auth.login'))

    # Error handlers for debugging
    @app.errorhandler(404)
    def not_found_error(error):
        from flask import request
        print(f"DEBUG: 404 error for URL: {request.url}")
        print(f"DEBUG: Request path: {request.path}")
        print(f"DEBUG: Request method: {request.method}")
        return f"404 Not Found: {request.url}<br>Path: {request.path}<br>Method: {request.method}", 404

    @app.errorhandler(500)
    def internal_error(error):
        from flask import request
        print(f"DEBUG: 500 error for URL: {request.url}")
        print(f"DEBUG: Error details: {str(error)}")
        import traceback
        print(f"DEBUG: Traceback: {traceback.format_exc()}")
        return f"500 Internal Server Error: {request.url}<br>Error: {str(error)}", 500

    return app
