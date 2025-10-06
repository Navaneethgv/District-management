from flask import Blueprint, render_template, jsonify, current_app
from flask_login import login_required, current_user
from app.models.models import Project, Department, User, AuditLog, ProjectUpdate, Document
from sqlalchemy import func
from app import db

def calculate_department_utilization(department_id):
    dept_allocated = db.session.query(func.sum(Project.budget_allocated))\
        .filter_by(department_id=department_id).scalar() or 0
    dept_spent = db.session.query(func.sum(Project.budget_spent))\
        .filter_by(department_id=department_id).scalar() or 0
    return (dept_spent / dept_allocated * 100) if dept_allocated > 0 else 0

bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@bp.route('/')
@login_required
def index():
    # Route users to appropriate dashboards based on role
    user_role = current_user.role

    if user_role == 'super_admin':
        # Super Admin gets redirected to platform management dashboard
        from flask import redirect, url_for
        return redirect(url_for('admin.super_admin_dashboard'))
    
    elif user_role == 'department_admin':
        # Department Admin gets redirected to the dedicated department admin dashboard
        from flask import redirect, url_for
        return redirect(url_for('department_admin.dashboard'))
    
    # District Admin (District Collector) and others use the main dashboard
    # Get common data for all users
    user_info = {
        'name': current_user.username,
        'email': current_user.email,
        'role': user_role,
        'department': current_user.department.name if current_user.department else None
    }

    # Role-specific data
    dashboard_data = {}

    if user_role == 'district_admin':
        dashboard_data = get_district_admin_data()
    else:  # data_operator
        dashboard_data = get_data_operator_data()

    return render_template('dashboard/index.html',
                         user_info=user_info,
                         dashboard_data=dashboard_data,
                         user_role=user_role)

@bp.route('/workflow')
@login_required
def workflow():
    """Show the government project workflow explanation"""
    return render_template('workflow.html')

def get_super_admin_data():
    """Get data for super admin dashboard"""
    total_users = User.query.count()
    total_departments = Department.query.count()
    total_districts = db.session.query(func.count(func.distinct(Department.district_id))).scalar() or 0

    # User statistics by role
    user_roles = db.session.query(
        User.role,
        func.count(User.id)
    ).group_by(User.role).all()

    # Recent activity logs
    recent_activity = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(10).all()

    return {
        'total_users': total_users,
        'total_departments': total_departments,
        'total_districts': total_districts,
        'user_roles': user_roles,
        'recent_activity': recent_activity,
        'widgets': ['user_stats', 'system_overview', 'recent_activity', 'quick_actions']
    }

def get_district_admin_data():
    """Get data for district admin dashboard"""
    # Get the current user's district
    district_id = current_user.district_id

    # Get all departments in this district to use in filtering projects
    district_dept_ids = [dept.id for dept in Department.query.filter_by(district_id=district_id).all()]

    # Get district-wide project statistics
    ongoing = Project.query.filter(
        Project.department_id.in_(district_dept_ids),
        Project.status == 'In Progress'
    ).count()
    completed = Project.query.filter(
        Project.department_id.in_(district_dept_ids),
        Project.status == 'Completed'
    ).count()
    delayed = Project.query.filter(
        Project.department_id.in_(district_dept_ids),
        Project.status != 'Completed',
        Project.target_end_date < func.current_date()
    ).count()

    # Calculate overall budget utilization for the district
    total_allocated = db.session.query(func.sum(Project.budget_allocated))\
        .filter(Project.department_id.in_(district_dept_ids)).scalar() or 0
    total_spent = db.session.query(func.sum(Project.budget_spent))\
        .filter(Project.department_id.in_(district_dept_ids)).scalar() or 0
    budget_utilization = (total_spent / total_allocated * 100) if total_allocated > 0 else 0

    # Get department statistics for this district only
    departments = []
    for dept in Department.query.filter_by(district_id=district_id).all():
        dept_stats = {
            'name': dept.name,
            'ongoing_projects': Project.query.filter_by(department_id=dept.id, status='In Progress').count(),
            'budget_utilization': calculate_department_utilization(dept.id)
        }
        departments.append(dept_stats)

    # Get projects with location data for map - only for this district
    projects = Project.query.filter(
        Project.department_id.in_(district_dept_ids),
        Project.latitude.isnot(None),
        Project.longitude.isnot(None)
    ).all()

    # Get recent project updates for this district's projects
    recent_updates = (ProjectUpdate.query
        .join(Project)
        .filter(Project.department_id.in_(district_dept_ids))
        .order_by(ProjectUpdate.timestamp.desc())
        .limit(5)
        .all())

    return {
        'ongoing_projects': ongoing,
        'completed_projects': completed,
        'delayed_projects': delayed,
        'total_budget': float(total_allocated),  # Add total_budget for template
        'total_spent': float(total_spent),
        'budget_utilization': budget_utilization,
        'departments': departments,
        'projects': projects,
        'recent_updates': recent_updates,
        'widgets': ['project_overview', 'budget_utilization', 'department_stats', 'project_map']
    }

def get_data_operator_data():
    """Get data for data operator dashboard"""
    # Get projects the user can access (based on department or all if no department)
    if current_user.department_id:
        projects = Project.query.filter_by(department_id=current_user.department_id).all()
    else:
        projects = Project.query.all()

    # Get recent documents uploaded by user
    recent_docs = Document.query.filter_by(uploaded_by=current_user.id)\
        .order_by(Document.uploaded_at.desc()).limit(5).all()

    return {
        'projects_count': len(projects),
        'recent_documents': recent_docs,
        'total_budget': 0.0,  # Add default budget values for template compatibility
        'total_spent': 0.0,
        'budget_utilization': 0,
        'widgets': ['my_projects', 'recent_uploads', 'quick_actions']
    }

@bp.route('/department-heads')
@login_required
def department_heads():
    """
    Allow District Collectors to manage department administrators
    """
    # Only district admins can access this page
    if current_user.role != 'district_admin':
        from flask import flash, redirect, url_for
        flash('Access denied. District Collector privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Get all departments for this district
    district_id = current_user.district_id
    departments = Department.query.filter_by(district_id=district_id).all()
    
    # Get existing department admin users for this district
    dept_admins = User.query.filter_by(
        district_id=district_id,
        role='department_admin'
    ).all()
    
    # Create a mapping of department_id to admin for easier access in template
    dept_admin_map = {}
    for admin in dept_admins:
        if admin.department_id:
            dept_admin_map[admin.department_id] = admin
    
    return render_template(
        'dashboard/department_heads.html',
        departments=departments,
        dept_admin_map=dept_admin_map
    )

@bp.route('/department-heads/create/<int:department_id>', methods=['GET', 'POST'])
@login_required
def create_department_head(department_id):
    """
    Allow District Collectors to create a department head for a specific department
    """
    from flask import request, flash, redirect, url_for
    
    # Only district admins can access this page
    if current_user.role != 'district_admin':
        flash('Access denied. District Collector privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Verify this department belongs to the current user's district
    department = Department.query.get_or_404(department_id)
    if department.district_id != current_user.district_id:
        flash('You can only create administrators for departments in your district.', 'error')
        return redirect(url_for('dashboard.department_heads'))
    
    # Check if a department admin already exists for this department
    existing_admin = User.query.filter_by(
        department_id=department_id,
        role='department_admin'
    ).first()
    
    if request.method == 'POST':
        # Process form submission
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        # Not using full_name as it's not in the User model
        # full_name = request.form.get('full_name', '')
        
        if not all([email, username, password]):
            flash('All fields are required.', 'error')
        else:
            # Check if username or email already exists
            email_exists = User.query.filter_by(email=email).first()
            username_exists = User.query.filter_by(username=username).first()
            
            if email_exists and (not existing_admin or existing_admin.email != email):
                flash('Email already exists.', 'error')
            elif username_exists and (not existing_admin or existing_admin.username != username):
                flash('Username already exists.', 'error')
            else:
                try:
                    if existing_admin:
                        # Update existing admin
                        existing_admin.email = email
                        existing_admin.username = username
                        if password:
                            existing_admin.set_password(password)
                        db.session.commit()
                        flash(f'Department administrator for {department.name} updated successfully.', 'success')
                    else:
                        # Create new department admin
                        new_admin = User(
                            username=username,
                            email=email,
                            role='department_admin',
                            district_id=current_user.district_id,
                            department_id=department_id,
                            is_active=True
                        )
                        new_admin.set_password(password)
                        db.session.add(new_admin)
                        
                        # Create audit log
                        log = AuditLog(
                            user_id=current_user.id,
                            action='create_department_admin',
                            details=f'Created department administrator {username} for {department.name}'
                        )
                        db.session.add(log)
                        db.session.commit()
                        
                        flash(f'Department administrator for {department.name} created successfully.', 'success')
                    
                    return redirect(url_for('dashboard.department_heads'))
                    
                except Exception as e:
                    db.session.rollback()
                    flash(f'Error creating department administrator: {str(e)}', 'error')
    
    return render_template(
        'dashboard/department_head_form.html',
        department=department,
        admin=existing_admin
    )
