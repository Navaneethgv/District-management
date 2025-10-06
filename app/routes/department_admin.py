from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, make_response
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from sqlalchemy import func, desc
from app.models.models import Project, Department, ProjectUpdate, User
from app import db
import csv
import io
import uuid

bp = Blueprint('department_admin', __name__, url_prefix='/department-admin')

@bp.route('/')
@bp.route('/dashboard')
@login_required
def dashboard():
    """Department Admin Dashboard - Main entry point"""
    
    # Ensure user is a department admin
    if current_user.role != 'department_admin':
        flash('Access denied. Department admin privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    if not current_user.department_id:
        flash('No department assigned', 'error')
        return redirect(url_for('dashboard.index'))

    department = Department.query.get(current_user.department_id)
    
    # Get all projects for this department
    projects = Project.query.filter_by(department_id=current_user.department_id)\
        .order_by(Project.updated_at.desc()).all()
    
    # Add last update info to each project
    for project in projects:
        project.last_update = ProjectUpdate.query.filter_by(project_id=project.id)\
            .order_by(ProjectUpdate.timestamp.desc()).first()
    
    # Calculate dashboard metrics
    total_projects = len(projects)
    active_projects = len([p for p in projects if p.status == 'In Progress'])
    completed_projects = len([p for p in projects if p.status == 'Completed'])
    blocked_projects = len([p for p in projects if p.status == 'Blocked'])
    
    # Budget calculations - handle None values
    total_budget = sum([p.budget_allocated or 0 for p in projects])
    total_spent = sum([p.budget_spent or 0 for p in projects])
    budget_utilization = (total_spent / total_budget * 100) if total_budget > 0 else 0
    
    # Today's updates count
    today = datetime.now().date()
    todays_updates = ProjectUpdate.query.join(Project)\
        .filter(Project.department_id == current_user.department_id)\
        .filter(func.date(ProjectUpdate.timestamp) == today).count()
    
    # Recent updates (last 10)
    recent_updates = ProjectUpdate.query.join(Project)\
        .filter(Project.department_id == current_user.department_id)\
        .order_by(ProjectUpdate.timestamp.desc())\
        .limit(10).all()
    
    dashboard_data = {
        'total_projects': total_projects,
        'active_projects': active_projects,
        'completed_projects': completed_projects,
        'blocked_projects': blocked_projects,
        'todays_updates': todays_updates,
        'budget': {
            'allocated': float(total_budget),
            'spent': float(total_spent),
            'utilization': float(budget_utilization),
            'remaining': float(total_budget - total_spent)
        },
        'recent_updates': recent_updates
    }
    
    return render_template('department_admin/dashboard_overview.html',
                         projects=projects,
                         dashboard_data=dashboard_data,
                         department=department)

@bp.route('/projects')
@login_required
def projects():
    """Projects Management Page"""
    
    if current_user.role != 'department_admin':
        flash('Access denied. Department admin privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    if not current_user.department_id:
        flash('No department assigned', 'error')
        return redirect(url_for('dashboard.index'))

    department = Department.query.get(current_user.department_id)
    projects = Project.query.filter_by(department_id=current_user.department_id)\
        .order_by(Project.updated_at.desc()).all()
    
    return render_template('department_admin/projects.html', 
                         department=department,
                         projects=projects)

@bp.route('/projects/add', methods=['POST'])
@login_required
def add_project():
    """Add a new project to the department"""
    
    if current_user.role != 'department_admin':
        return jsonify({'success': False, 'message': 'Access denied'})
    
    if not current_user.department_id:
        return jsonify({'success': False, 'message': 'No department assigned'})

    try:
        # Create new project
        project = Project(
            name=request.form['name'],
            description=request.form.get('description', ''),
            unique_id=f"PRJ-{uuid.uuid4().hex[:8].upper()}",
            department_id=current_user.department_id,  # Automatically assign to current user's department
            start_date=datetime.strptime(request.form['start_date'], '%Y-%m-%d').date(),
            target_end_date=datetime.strptime(request.form['end_date'], '%Y-%m-%d').date(),
            budget_allocated=float(request.form['budget_allocated']),
            status=request.form.get('status', 'Planning'),
            progress_percentage=0.0
        )
        
        db.session.add(project)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Project added successfully'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error adding project: {str(e)}'})

@bp.route('/daily-updates')
@login_required  
def daily_updates():
    """Daily Updates Management Page - GET route"""
    
    if current_user.role != 'department_admin':
        flash('Access denied. Department admin privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    if not current_user.department_id:
        flash('No department assigned', 'error')
        return redirect(url_for('dashboard.index'))

    department = Department.query.get(current_user.department_id)
    projects = Project.query.filter_by(department_id=current_user.department_id).all()
    
    # Get recent updates
    recent_updates = ProjectUpdate.query.join(Project)\
        .filter(Project.department_id == current_user.department_id)\
        .order_by(ProjectUpdate.timestamp.desc())\
        .limit(50).all()
    
    # Calculate stats
    from datetime import timedelta
    current_date = datetime.now()
    week_start = current_date - timedelta(days=7)
    
    total_updates = len(recent_updates)
    weekly_updates = len([u for u in recent_updates if u.timestamp >= week_start])
    daily_average = round(weekly_updates / 7, 1) if weekly_updates > 0 else 0
    
    return render_template('department_admin/daily_updates.html', 
                         department=department,
                         projects=projects,
                         recent_updates=recent_updates,
                         current_date=current_date,
                         total_updates=total_updates,
                         weekly_updates=weekly_updates,
                         daily_average=daily_average)

@bp.route('/reports')
@login_required
def reports():
    """Reports Management Page"""
    
    if current_user.role != 'department_admin':
        flash('Access denied. Department admin privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    if not current_user.department_id:
        flash('No department assigned', 'error')
        return redirect(url_for('dashboard.index'))

    department = Department.query.get(current_user.department_id)
    projects = Project.query.filter_by(department_id=current_user.department_id).all()
    
    # Get recent updates count
    total_updates = ProjectUpdate.query.join(Project)\
        .filter(Project.department_id == current_user.department_id)\
        .count()
    
    # Calculate dashboard metrics for reports
    dashboard_data = {
        'total_projects': len(projects),
        'total_budget_allocated': sum([p.budget_allocated or 0 for p in projects]),
        'budget_utilization': (sum([p.budget_spent or 0 for p in projects]) / sum([p.budget_allocated or 0 for p in projects]) * 100) if sum([p.budget_allocated or 0 for p in projects]) > 0 else 0,
    }
    
    from datetime import timedelta
    current_date = datetime.now()
    
    return render_template('department_admin/reports.html', 
                         department=department,
                         projects=projects,
                         dashboard_data=dashboard_data,
                         total_updates=total_updates,
                         current_date=current_date,
                         timedelta=timedelta)

@bp.route('/daily-updates', methods=['POST'])
@login_required
def add_daily_update():
    """Add a daily update for a project"""
    
    try:
        project_id = request.form.get('project_id')
        update_text = request.form.get('update_text')
        progress_percentage = request.form.get('progress_percentage', type=int)
        daily_budget_spent = request.form.get('daily_budget_spent', type=float) or 0
        
        # Validate project belongs to current user's department
        project = Project.query.filter_by(
            id=project_id, 
            department_id=current_user.department_id
        ).first()
        
        if not project:
            return jsonify({'success': False, 'message': 'Project not found or access denied'})
        
        # Create new project update
        update = ProjectUpdate(
            project_id=project_id,
            update_text=update_text,
            progress_percentage=progress_percentage,
            budget_spent=daily_budget_spent,
            updated_by=current_user.id,
            timestamp=datetime.utcnow()
        )
        
        # Update project progress and budget
        if progress_percentage is not None:
            project.progress_percentage = progress_percentage
        
        if daily_budget_spent > 0:
            project.budget_spent = (project.budget_spent or 0) + daily_budget_spent
        
        project.updated_at = datetime.utcnow()
        
        db.session.add(update)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Update added successfully'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error adding update: {str(e)}'})

@bp.route('/projects/<int:project_id>')
@login_required
def project_detail(project_id):
    """View detailed project information"""
    
    project = Project.query.filter_by(
        id=project_id, 
        department_id=current_user.department_id
    ).first()
    
    if not project:
        flash('Project not found or access denied', 'error')
        return redirect(url_for('department_admin.dashboard'))
    
    # Get all updates for this project
    updates = ProjectUpdate.query.filter_by(project_id=project_id)\
        .order_by(ProjectUpdate.timestamp.desc()).all()
    
    return render_template('department_admin/project_detail.html',
                         project=project,
                         updates=updates)

@bp.route('/reports/<report_type>')
@login_required
def generate_report(report_type):
    """Generate HTML reports for department admin that can be printed to PDF"""
    
    department = Department.query.get(current_user.department_id)
    projects = Project.query.filter_by(department_id=current_user.department_id).all()
    
    # Calculate report data
    total_allocated = sum([p.budget_allocated or 0 for p in projects])
    total_spent = sum([p.budget_spent or 0 for p in projects])
    remaining = total_allocated - total_spent
    utilization = (total_spent / total_allocated * 100) if total_allocated > 0 else 0
    
    # Get recent updates for activity report
    recent_updates = ProjectUpdate.query.join(Project)\
        .filter(Project.department_id == current_user.department_id)\
        .order_by(ProjectUpdate.timestamp.desc())\
        .limit(30).all()
    
    report_data = {
        'department': department,
        'projects': projects,
        'total_allocated': total_allocated,
        'total_spent': total_spent,
        'remaining': remaining,
        'utilization': utilization,
        'recent_updates': recent_updates,
        'current_time': datetime.now(),
        'total_projects': len(projects),
        'active_projects': len([p for p in projects if p.status == 'In Progress']),
        'completed_projects': len([p for p in projects if p.status == 'Completed']),
        'success_rate': (len([p for p in projects if p.status == 'Completed']) / len(projects) * 100) if len(projects) > 0 else 0
    }
    
    # Determine template based on report type
    if report_type == 'department':
        return render_template('department_admin/reports/department_summary.html', **report_data)
    elif report_type == 'budget':
        return render_template('department_admin/reports/budget_analysis.html', **report_data)
    elif report_type == 'activity':
        return render_template('department_admin/reports/activity_report.html', **report_data)
    else:
        return render_template('department_admin/reports/department_summary.html', **report_data)

@bp.route('/projects/export')
@login_required
def export_projects():
    """Export projects to CSV"""
    
    # Ensure user is a department admin
    if current_user.role != 'department_admin':
        flash('Access denied. Department admin privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    if not current_user.department_id:
        flash('No department assigned', 'error')
        return redirect(url_for('dashboard.index'))

    # Get all projects for this department
    projects = Project.query.filter_by(department_id=current_user.department_id)\
        .order_by(Project.name).all()
    
    # Create CSV data
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Project Name', 'Description', 'Status', 'Start Date', 'End Date',
        'Budget Allocated', 'Budget Spent', 'Budget Remaining', 'Progress %',
        'Created At', 'Last Updated'
    ])
    
    # Write project data
    for project in projects:
        budget_remaining = (project.budget_allocated or 0) - (project.budget_spent or 0)
        writer.writerow([
            project.name,
            project.description or '',
            project.status,
            project.start_date.strftime('%Y-%m-%d') if project.start_date else '',
            project.end_date.strftime('%Y-%m-%d') if project.end_date else '',
            project.budget_allocated or 0,
            project.budget_spent or 0,
            budget_remaining,
            project.progress_percentage or 0,
            project.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            project.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        ])
    
    # Create response
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename=projects_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    response.headers['Content-Type'] = 'text/csv'
    
    return response

def get_most_active_project(updates):
    """Helper function to find most active project"""
    project_counts = {}
    for update in updates:
        project_name = update.project.name
        project_counts[project_name] = project_counts.get(project_name, 0) + 1
    
    if project_counts:
        most_active = max(project_counts, key=project_counts.get)
        return f"{most_active} ({project_counts[most_active]} updates)"
    return "No updates found"
