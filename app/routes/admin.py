from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, jsonify
from flask_login import login_required, current_user
from app.models.models import User, Department, AuditLog, Project, District
from app import db
from datetime import datetime, timedelta
import pytz
from sqlalchemy import func
import csv
import io
import uuid

bp = Blueprint('admin', __name__, url_prefix='/admin')

def get_local_time(utc_datetime):
    """Convert UTC datetime to local timezone"""
    if not utc_datetime:
        return None
    
    # Assume UTC timezone for stored datetime
    if utc_datetime.tzinfo is None:
        utc_datetime = pytz.utc.localize(utc_datetime)
    
    # Convert to local timezone (you can change this to your specific timezone)
    # Using Indian Standard Time (IST) as an example
    local_tz = pytz.timezone('Asia/Kolkata')
    local_time = utc_datetime.astimezone(local_tz)
    
    return local_time

def require_super_admin():
    if not current_user.is_authenticated or current_user.role != 'super_admin':
        flash('You do not have permission to access this area', 'error')
        return redirect(url_for('dashboard.index'))
    return None

@bp.route('/dashboard')
@login_required
def dashboard():
    check = require_super_admin()
    if check:
        return check

    # Redirect to appropriate dashboard based on role
    return redirect(url_for('admin.super_admin_dashboard'))

@bp.route('/super-admin')
@login_required
def super_admin_dashboard():
    check = require_super_admin()
    if check:
        return check

    # Get platform-wide statistics
    total_districts = db.session.query(func.count(func.distinct(Department.district_id))).scalar() or 0
    total_users = User.query.count()
    total_departments = Department.query.count()
    
    # User statistics by role
    user_roles = db.session.query(
        User.role,
        func.count(User.id)
    ).group_by(User.role).all()
    
    # Convert to dictionary for template
    user_roles_dict = {role: count for role, count in user_roles}
    
    # Recent audit logs
    recent_logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(10).all()
    
    # Active users in last 24 hours
    twenty_four_hours_ago = datetime.utcnow() - timedelta(days=1)
    active_users = User.query.filter(User.last_login >= twenty_four_hours_ago).count()

    return render_template('admin/super_admin_dashboard.html',
        total_districts=total_districts,
        total_users=total_users,
        total_departments=total_departments,
        user_roles=user_roles_dict,
        recent_logs=recent_logs,
        active_users=active_users)

@bp.route('/users')
@login_required
def users():
    check = require_super_admin()
    if check:
        return check
    
    users = User.query.all()
    departments = Department.query.all()
    return render_template('admin/users.html', users=users, departments=departments)

@bp.route('/users/new', methods=['GET', 'POST'])
@login_required
def new_user():
    check = require_super_admin()
    if check:
        return check

    if request.method == 'POST':
        try:
            user = User(
                username=request.form['username'],
                email=request.form['email'],
                role=request.form['role']
            )
            if request.form['department_id']:
                user.department_id = int(request.form['department_id'])
            
            user.set_password(request.form['password'])
            db.session.add(user)
            
            # Log the action
            log = AuditLog(
                user_id=current_user.id,
                action='create_user',
                details=f"Created user {user.username} with role {user.role}"
            )
            db.session.add(log)
            
            db.session.commit()
            flash('User created successfully', 'success')
            return redirect(url_for('admin.users'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating user: {str(e)}', 'error')

    departments = Department.query.all()
    return render_template('admin/user_form.html', departments=departments)

@bp.route('/users/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_user(id):
    check = require_super_admin()
    if check:
        return check

    user = User.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            user.username = request.form['username']
            user.email = request.form['email']
            user.role = request.form['role']
            user.department_id = int(request.form['department_id']) if request.form['department_id'] else None
            
            # Only update password if provided (for edit mode)
            password = request.form.get('password', '').strip()
            if password:
                user.set_password(password)
            
            # Log the action
            log = AuditLog(
                user_id=current_user.id,
                action='edit_user',
                details=f"Updated user {user.username}"
            )
            db.session.add(log)
            
            db.session.commit()
            flash('User updated successfully', 'success')
            return redirect(url_for('admin.users'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating user: {str(e)}', 'error')

    departments = Department.query.all()
    return render_template('admin/user_form.html', user=user, departments=departments)

@bp.route('/users/<int:id>')
@login_required
def view_user(id):
    check = require_super_admin()
    if check:
        return check

    user = User.query.get_or_404(id)
    return render_template('admin/user_detail.html', user=user)

@bp.route('/users/<int:id>/toggle-status', methods=['POST'])
@login_required
def toggle_user_status(id):
    check = require_super_admin()
    if check:
        return check

    user = User.query.get_or_404(id)
    try:
        user.is_active = not user.is_active
        
        # Log the action
        log = AuditLog(
            user_id=current_user.id,
            action='toggle_user_status',
            details=f"{'Activated' if user.is_active else 'Deactivated'} user {user.username}"
        )
        db.session.add(log)
        
        db.session.commit()
        flash(f'User {user.username} {"activated" if user.is_active else "deactivated"} successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error toggling user status: {str(e)}', 'error')
    
    return redirect(url_for('admin.users'))

@bp.route('/test-logs')
@login_required
def test_logs():
    """Generate test audit logs for demonstration"""
    check = require_super_admin()
    if check:
        return check
    
    try:
        # Get current time in IST
        local_tz = pytz.timezone('Asia/Kolkata')
        now_local = datetime.now(local_tz)
        now_utc = now_local.astimezone(pytz.utc).replace(tzinfo=None)
        
        # Create some sample audit logs with different timestamps
        sample_logs = [
            AuditLog(
                user_id=current_user.id,
                action='system_maintenance',
                details='Performed routine system maintenance and cleanup',
                timestamp=now_utc - timedelta(minutes=5)
            ),
            AuditLog(
                user_id=current_user.id,
                action='district_setup',
                details='Setup new district: Sample District with collector account',
                timestamp=now_utc - timedelta(hours=1)
            ),
            AuditLog(
                user_id=current_user.id,
                action='backup_database',
                details='Scheduled database backup completed successfully',
                timestamp=now_utc - timedelta(hours=3)
            ),
            AuditLog(
                user_id=current_user.id,
                action='create_user',
                details='Created new district collector account for Mumbai District',
                timestamp=now_utc - timedelta(hours=12)
            ),
            AuditLog(
                user_id=current_user.id,
                action='edit_user',
                details='Updated user permissions for department admin',
                timestamp=now_utc - timedelta(days=1)
            )
        ]
        
        for log in sample_logs:
            db.session.add(log)
        
        db.session.commit()
        flash('Test audit logs created successfully! Check the Recent Platform Activities section.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating test logs: {str(e)}', 'error')
    
    return redirect(url_for('admin.super_admin_dashboard'))

@bp.route('/district-credentials')
@login_required
def district_credentials():
    """Show all district collector login credentials"""
    check = require_super_admin()
    if check:
        return check
    
    # Get all district collectors with their district information
    collectors = db.session.query(User, District).join(
        District, User.district_id == District.id
    ).filter(User.role == 'district_admin').all()
    
    return render_template('admin/district_credentials.html', collectors=collectors)

@bp.route('/clear-test-logs')
@login_required
def clear_test_logs():
    """Clear test audit logs"""
    check = require_super_admin()
    if check:
        return check
    
    try:
        # Delete test logs (logs with specific test actions)
        test_actions = ['system_maintenance', 'district_setup', 'backup_database']
        AuditLog.query.filter(AuditLog.action.in_(test_actions)).delete()
        
        db.session.commit()
        flash('Test audit logs cleared successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error clearing test logs: {str(e)}', 'error')
    
    return redirect(url_for('admin.super_admin_dashboard'))

@bp.route('/audit-logs')
@login_required
def audit_logs():
    check = require_super_admin()
    if check:
        return check
    
    page = request.args.get('page', 1, type=int)
    per_page = 50
    
    logs = AuditLog.query\
        .order_by(AuditLog.timestamp.desc())\
        .paginate(page=page, per_page=per_page)
    
    return render_template('admin/audit_logs.html', logs=logs)

@bp.route('/export-audit-logs')
@login_required
def export_audit_logs():
    check = require_super_admin()
    if check:
        return check
    
    # Create a string buffer
    si = io.StringIO()
    cw = csv.writer(si)
    
    # Write header
    cw.writerow(['Timestamp', 'User', 'Action', 'Details'])
    
    # Write data
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).all()
    for log in logs:
        cw.writerow([
            log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            log.user.username,
            log.action,
            log.details
        ])
    
    output = si.getvalue()
    si.close()
    
    # Create the response
    from flask import Response
    return Response(
        output,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=audit_logs.csv'}
    )

@bp.route('/system-settings', methods=['GET', 'POST'])
@login_required
def system_settings():
    check = require_super_admin()
    if check:
        return check

    if request.method == 'POST':
        try:
            # Update system settings
            current_app.config['SITE_TITLE'] = request.form.get('site_title', 'District Dashboard')
            current_app.config['MAINTENANCE_MODE'] = request.form.get('maintenance_mode') == 'on'
            
            flash('System settings updated successfully', 'success')
        except Exception as e:
            flash(f'Error updating system settings: {str(e)}', 'error')
    
    return render_template('admin/system_settings.html')

# Project management routes for super admin - DISABLED
# @bp.route('/projects')
# @login_required
# def projects():
#     check = require_super_admin()
#     if check:
#         return check
#     
#     page = request.args.get('page', 1, type=int)
#     per_page = 10
#     
#     projects = Project.query.join(Department).paginate(
#         page=page, per_page=per_page, error_out=False
#     )
#     
#     return render_template('admin/projects.html', projects=projects)

# @bp.route('/projects/new', methods=['GET', 'POST'])
# @login_required 
# def new_project():
#     check = require_super_admin()
#     if check:
#         return check
#     
#     if request.method == 'POST':
#         try:
#             # Generate unique project ID
#             unique_id = f"PROJ-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
#             
#             project = Project(
#                 name=request.form['name'],
#                 unique_id=unique_id,
#                 department_id=request.form['department_id'],
#                 start_date=datetime.strptime(request.form['start_date'], '%Y-%m-%d').date(),
#                 target_end_date=datetime.strptime(request.form['target_end_date'], '%Y-%m-%d').date(),
#                 budget_allocated=float(request.form['budget_allocated']),
#                 status=request.form['status'],
#                 progress_percentage=float(request.form.get('progress_percentage', 0)),
#                 latitude=float(request.form['latitude']) if request.form.get('latitude') else None,
#                 longitude=float(request.form['longitude']) if request.form.get('longitude') else None
#             )
#             
#             db.session.add(project)
#             db.session.commit()
#             
#             # Log the action
#             audit_log = AuditLog(
#                 user_id=current_user.id,
#                 action='create_project',
#                 details=f'Created project: {project.name} ({project.unique_id})'
#             )
#             db.session.add(audit_log)
#             db.session.commit()
#             
#             flash('Project created successfully!', 'success')
#             return redirect(url_for('admin.projects'))
#             
#         except Exception as e:
#             db.session.rollback()
#             flash(f'Error creating project: {str(e)}', 'error')
#     
#     departments = Department.query.all()
#     return render_template('admin/new_project.html', departments=departments)

# @bp.route('/projects/<int:id>/edit', methods=['GET', 'POST'])
# @login_required
# def edit_project(id):
#     check = require_super_admin()
#     if check:
#         return check
#     
#     project = Project.query.get_or_404(id)
#     
#     if request.method == 'POST':
#         try:
#             project.name = request.form['name']
#             project.department_id = request.form['department_id']
#             project.start_date = datetime.strptime(request.form['start_date'], '%Y-%m-%d').date()
#             project.target_end_date = datetime.strptime(request.form['target_end_date'], '%Y-%m-%d').date()
#             project.budget_allocated = float(request.form['budget_allocated'])
#             project.budget_spent = float(request.form.get('budget_spent', 0))
#             project.status = request.form['status']
#             project.progress_percentage = float(request.form.get('progress_percentage', 0))
#             project.latitude = float(request.form['latitude']) if request.form.get('latitude') else None
#             project.longitude = float(request.form['longitude']) if request.form.get('longitude') else None
#             
#             db.session.commit()
#             
#             # Log the action
#             audit_log = AuditLog(
#                 user_id=current_user.id,
#                 action='edit_project', 
#                 details=f'Edited project: {project.name} ({project.unique_id})'
#             )
#             db.session.add(audit_log)
#             db.session.commit()
#             
#             flash('Project updated successfully!', 'success')
#             return redirect(url_for('admin.projects'))
#             
#         except Exception as e:
#             db.session.rollback()
#             flash(f'Error updating project: {str(e)}', 'error')
#     
#     departments = Department.query.all()
#     return render_template('admin/edit_project.html', project=project, departments=departments)

# @bp.route('/projects/<int:id>/delete', methods=['POST'])
# @login_required
# def delete_project(id):
#     check = require_super_admin()
#     if check:
#         return check
#     
#     project = Project.query.get_or_404(id)
#     project_name = project.name
#     project_unique_id = project.unique_id
#     
#     try:
#         db.session.delete(project)
#         db.session.commit()
#         
#         # Log the action
#         audit_log = AuditLog(
#             user_id=current_user.id,
#             action='delete_project',
#             details=f'Deleted project: {project_name} ({project_unique_id})'
#         )
#         db.session.add(audit_log)
#         db.session.commit()
#         
#         flash('Project deleted successfully!', 'success')
#     except Exception as e:
#         db.session.rollback()
#         flash(f'Error deleting project: {str(e)}', 'error')
#     
#     return redirect(url_for('admin.projects'))

# District Collector specific routes
@bp.route('/broadcast', methods=['POST'])
@login_required
def broadcast_message():
    """Send broadcast messages to department heads"""
    if current_user.role != 'district_admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    data = request.get_json()
    message = data.get('message')
    department = data.get('department')
    
    if not message:
        return jsonify({'success': False, 'error': 'Message is required'}), 400
    
    try:
        # Log the broadcast action
        audit_log = AuditLog(
            user_id=current_user.id,
            action='broadcast_message',
            details=f'Broadcast to {department}: {message[:50]}...'
        )
        db.session.add(audit_log)
        db.session.commit()
        
        # In a real implementation, you would send emails/notifications here
        return jsonify({'success': True, 'message': 'Broadcast sent successfully'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@bp.route('/department-heads')
@login_required  
def department_heads():
    """Manage department head accounts - District Collector only"""
    if current_user.role != 'district_admin':
        flash('Access denied. District Collector privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Get all department admin users
    dept_heads = User.query.filter_by(role='department_admin').all()
    
    return render_template('admin/department_heads.html', dept_heads=dept_heads)

@bp.route('/alerts')
@login_required
def critical_alerts():
    """View all critical alerts - District Collector dashboard"""
    if current_user.role != 'district_admin':
        flash('Access denied. District Collector privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Get critical alerts data
    delayed_projects = Project.query.filter(
        Project.status != 'Completed',
        Project.target_end_date < func.current_date()
    ).count()
    
    # Budget overruns (departments with >90% utilization)
    from app.routes.dashboard import calculate_department_utilization
    budget_alerts = []
    departments = Department.query.all()
    for dept in departments:
        utilization = calculate_department_utilization(dept.id)
        if utilization > 90:
            budget_alerts.append({
                'department': dept.name,
                'utilization': utilization
            })
    
    alerts_data = {
        'delayed_projects': delayed_projects,
        'budget_overruns': len(budget_alerts),
        'budget_alerts': budget_alerts
    }
    
    return render_template('admin/alerts.html', alerts_data=alerts_data)

@bp.route('/district-setup', methods=['GET', 'POST'])
@login_required
def district_setup():
    check = require_super_admin()
    if check:
        return check

    if request.method == 'POST':
        try:
            from app.models.models import District
            
            # Create District record
            district = District(
                name=request.form['district_name'],
                code=request.form['district_code']
            )
            db.session.add(district)
            db.session.flush()  # Get district ID
            
            # Create District Collector user account
            dc_user = User(
                username=request.form['dc_email'].split('@')[0],  # Use email prefix as username
                email=request.form['dc_email'],
                role='district_admin',
                district_id=district.id
            )
            dc_user.set_password(request.form['temp_password'])
            
            db.session.add(dc_user)
            db.session.flush()  # Get the user ID
            
            # Create standard departments for the district
            standard_departments = [
                'General Administration',
                'Revenue Department', 
                'District Planning Committee',
                'Information & Public Relations',
                'Health & Family Welfare',
                'Education Department',
                'Public Works Department',
                'Rural Development',
                'Agriculture Department',
                'Animal Husbandry',
                'Fisheries Department',
                'Forest Department'
            ]
            
            for dept_name in standard_departments:
                dept = Department(
                    name=f"{request.form['district_name']} - {dept_name}",
                    description=f"{dept_name} for {request.form['district_name']} District",
                    district_id=district.id
                )
                db.session.add(dept)
            
            db.session.commit()
            
            # Log the action
            log = AuditLog(
                user_id=current_user.id,
                action='district_setup',
                details=f"Set up new district: {request.form['district_name']} with District Collector: {request.form['dc_name']} (Email: {request.form['dc_email']})",
                timestamp=datetime.utcnow()
            )
            db.session.add(log)
            db.session.commit()
            
            flash(f'District setup completed successfully for {request.form["district_name"]}!', 'success')
            flash(f'District Collector login credentials - Email: {request.form["dc_email"]}, Password: {request.form["temp_password"]}', 'info')
            return redirect(url_for('admin.manage_districts'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error setting up district: {str(e)}', 'error')

    return render_template('admin/district_setup.html')

@bp.route('/manage-districts')
@login_required
def manage_districts():
    check = require_super_admin()
    if check:
        return check

    # Get all District Collectors
    district_collectors = User.query.filter_by(role='district_admin').all()
    
    # Calculate departments count for each district (simplified approach)
    departments_count = {}
    for collector in district_collectors:
        # Count departments that might belong to this district
        # This is a simplified approach - in a real system you'd have proper district-department relationships
        district_name = collector.username.split('_')[0] if '_' in collector.username else collector.username
        dept_count = Department.query.filter(Department.name.like(f'%{district_name}%')).count()
        departments_count[district_name] = dept_count if dept_count > 0 else 0
    
    return render_template('admin/manage_districts.html', 
                         district_collectors=district_collectors,
                         departments_count=departments_count)

@bp.route('/system-health')
@login_required
def system_health():
    check = require_super_admin()
    if check:
        return check

    # System health metrics with real data
    health_data = {
        'database_status': 'Healthy',  # Could add actual DB connection test
        'web_server_status': 'Online',
        'security_status': 'Secure',
        'active_sessions': User.query.filter(User.last_login >= datetime.utcnow() - timedelta(hours=1)).count(),
        'total_users': User.query.count(),
        'total_projects': Project.query.count(),
        'total_departments': Department.query.count(),
        'audit_logs_count': AuditLog.query.count(),
        'recent_logins': User.query.filter(User.last_login >= datetime.utcnow() - timedelta(days=7)).count()
    }
    
    return render_template('admin/system_health.html', health_data=health_data)

@bp.route('/department-templates')
@login_required
def department_templates():
    check = require_super_admin()
    if check:
        return check

    return render_template('admin/department_templates.html')

@bp.route('/user-activity')
@login_required
def user_activity():
    check = require_super_admin()
    if check:
        return check

    recent_activity = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(50).all()
    return render_template('admin/user_activity.html', recent_activity=recent_activity)

@bp.route('/maintenance-logs')
@login_required
def maintenance_logs():
    check = require_super_admin()
    if check:
        return check

    return render_template('admin/maintenance_logs.html')

@bp.route('/error-logs')
@login_required
def error_logs():
    check = require_super_admin()
    if check:
        return check

    return render_template('admin/error_logs.html')

@bp.route('/bulk-setup', methods=['GET', 'POST'])
@login_required
def bulk_setup():
    check = require_super_admin()
    if check:
        return check
    
    if request.method == 'POST':
        try:
            # Handle CSV upload
            if 'csv_file' in request.files:
                file = request.files['csv_file']
                if file and file.filename.endswith('.csv'):
                    stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
                    csv_reader = csv.DictReader(stream)
                    
                    districts_created = 0
                    for row in csv_reader:
                        # Expected CSV columns: district_name, district_type, dc_name, dc_email, temp_password
                        district_name = row.get('district_name', '').strip()
                        district_type = row.get('district_type', 'General').strip()
                        dc_name = row.get('dc_name', '').strip()
                        dc_email = row.get('dc_email', '').strip()
                        temp_password = row.get('temp_password', 'TempPass@123').strip()
                        
                        if not all([district_name, dc_name, dc_email]):
                            continue  # Skip incomplete rows
                        
                        # Check if district collector already exists
                        if User.query.filter_by(email=dc_email).first():
                            continue  # Skip if user already exists
                        
                        # Create District entry
                        from app.models.models import District
                        district = District(
                            name=district_name,
                            code=district_name[:3].upper() + str(districts_created + 1).zfill(3)
                        )
                        db.session.add(district)
                        db.session.flush()  # Get district ID
                        
                        # Create District Collector user account
                        dc_user = User(
                            username=dc_email.split('@')[0],
                            email=dc_email,
                            role='district_admin',
                            district_id=district.id
                        )
                        dc_user.set_password(temp_password)
                        db.session.add(dc_user)
                        db.session.flush()
                        
                        # Create standard departments for this district
                        standard_departments = [
                            'General Administration',
                            'Revenue Department', 
                            'District Planning Committee',
                            'Information & Public Relations',
                            'Health & Family Welfare',
                            'Education Department',
                            'Public Works Department',
                            'Rural Development',
                            'Agriculture Department',
                            'Animal Husbandry',
                            'Fisheries Department',
                            'Forest Department'
                        ]
                        
                        for dept_name in standard_departments:
                            dept = Department(
                                name=f"{district_name} - {dept_name}",
                                description=f"{dept_name} for {district_name} District",
                                district_id=district.id
                            )
                            db.session.add(dept)
                        
                        districts_created += 1
                    
                    db.session.commit()
                    
                    # Log the bulk action
                    log = AuditLog(
                        user_id=current_user.id,
                        action='bulk_district_setup',
                        details=f"Bulk setup completed: {districts_created} districts created with administrators and departments"
                    )
                    db.session.add(log)
                    db.session.commit()
                    
                    flash(f'Bulk setup completed! {districts_created} districts created successfully.', 'success')
                    return redirect(url_for('admin.manage_districts'))
                else:
                    flash('Please upload a valid CSV file.', 'error')
            else:
                flash('No file uploaded.', 'error')
                
        except Exception as e:
            db.session.rollback()
            flash(f'Error during bulk setup: {str(e)}', 'error')

    return render_template('admin/bulk_setup.html')
    
    return render_template('admin/system_settings.html')