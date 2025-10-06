from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.models.models import Department, Project
from app.database import db
from sqlalchemy import func

bp = Blueprint('departments', __name__, url_prefix='/departments')

@bp.route('/dashboard')
@login_required
def dashboard():
    # Get department based on user role
    if current_user.role == 'district_admin':
        departments = Department.query.all()
    elif current_user.role in ['department_admin', 'data_operator']:
        if not current_user.department_id:
            flash('No department assigned', 'error')
            return redirect(url_for('dashboard.index'))
        departments = [Department.query.get(current_user.department_id)]
    else:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard.index'))

    # Calculate statistics for each department
    department_stats = {}
    for dept in departments:
        # Project counts
        project_stats = db.session.query(
            Project.status,
            func.count(Project.id)
        ).filter(Project.department_id == dept.id)\
         .group_by(Project.status).all()
        
        status_counts = dict(project_stats)
        
        # Budget calculations
        budget_stats = db.session.query(
            func.sum(Project.budget_allocated).label('total_allocated'),
            func.sum(Project.budget_spent).label('total_spent')
        ).filter_by(department_id=dept.id).first()
        
        total_allocated = float(budget_stats.total_allocated or 0)
        total_spent = float(budget_stats.total_spent or 0)
        
        # Recent projects
        recent_projects = Project.query.filter_by(department_id=dept.id)\
            .order_by(Project.updated_at.desc())\
            .limit(5).all()
        
        # Progress calculation
        completed_count = status_counts.get('Completed', 0)
        total_count = sum(status_counts.values())
        progress = (completed_count / total_count * 100) if total_count > 0 else 0
        
        department_stats[dept.id] = {
            'projects': {
                'total': total_count,
                'completed': completed_count,
                'in_progress': status_counts.get('In Progress', 0),
                'blocked': status_counts.get('Blocked', 0),
                'not_started': status_counts.get('Not Started', 0)
            },
            'budget': {
                'allocated': total_allocated,
                'spent': total_spent,
                'utilization': (total_spent / total_allocated * 100) if total_allocated > 0 else 0
            },
            'progress': progress,
            'recent_projects': recent_projects
        }

    return render_template('departments/dashboard.html',
                         departments=departments,
                         department_stats=department_stats)

@bp.route('/<int:id>/projects')
@login_required
def department_projects(id):
    # Check access permissions
    if current_user.role == 'district_admin':
        department = Department.query.get_or_404(id)
    elif current_user.role in ['department_admin', 'data_operator']:
        if current_user.department_id != id:
            flash('Access denied', 'error')
            return redirect(url_for('dashboard.index'))
        department = Department.query.get_or_404(id)
    else:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Get projects with filters
    status_filter = request.args.get('status')
    date_filter = request.args.get('date')
    
    query = Project.query.filter_by(department_id=id)
    
    if status_filter:
        query = query.filter_by(status=status_filter)
    if date_filter:
        query = query.filter(Project.created_at >= date_filter)
    
    projects = query.order_by(Project.created_at.desc()).all()
    
    return render_template('departments/projects.html',
                         department=department,
                         projects=projects)

@bp.route('/<int:id>/analytics')
@login_required
def department_analytics(id):
    # Check access permissions
    if current_user.role == 'district_admin':
        department = Department.query.get_or_404(id)
    elif current_user.role in ['department_admin', 'data_operator']:
        if current_user.department_id != id:
            flash('Access denied', 'error')
            return redirect(url_for('dashboard.index'))
        department = Department.query.get_or_404(id)
    else:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Get analytics data
    monthly_stats = db.session.query(
        func.date_trunc('month', Project.created_at).label('month'),
        func.count(Project.id).label('total_projects'),
        func.sum(Project.budget_allocated).label('total_allocated'),
        func.sum(Project.budget_spent).label('total_spent')
    ).filter(Project.department_id == id)\
     .group_by('month')\
     .order_by('month')\
     .all()
    
    return render_template('departments/analytics.html',
                         department=department,
                         monthly_stats=monthly_stats)

@bp.route('/<int:id>/staff')
@login_required
def department_staff(id):
    # Check access permissions
    if current_user.role == 'district_admin':
        department = Department.query.get_or_404(id)
    elif current_user.role in ['department_admin', 'data_operator']:
        if current_user.department_id != id:
            flash('Access denied', 'error')
            return redirect(url_for('dashboard.index'))
        department = Department.query.get_or_404(id)
    else:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard.index'))
    
    return render_template('departments/staff.html',
                         department=department)
