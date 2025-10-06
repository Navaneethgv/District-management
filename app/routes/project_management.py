from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, make_response
from flask_login import login_required, current_user
from app.models.models import Project, ProjectUpdate, Department, User, Document
from app.database import db
from sqlalchemy import func, and_, desc
from datetime import datetime, date, timedelta
import json

bp = Blueprint('project_management', __name__, url_prefix='/projects')

@bp.route('/dashboard')
@login_required
def project_dashboard():
    """
    Dedicated Project Management Dashboard for Department Admins
    """
    if current_user.role != 'department_admin':
        flash('Access denied. Department administrator privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    if not current_user.department_id:
        flash('No department assigned', 'error')
        return redirect(url_for('dashboard.index'))
    
    department = Department.query.get(current_user.department_id)
    
    # Get all projects for this department
    projects = Project.query.filter_by(department_id=current_user.department_id)\
        .order_by(Project.updated_at.desc()).all()
    
    # Calculate dashboard metrics
    total_projects = len(projects)
    active_projects = [p for p in projects if p.status == 'In Progress']
    completed_projects = [p for p in projects if p.status == 'Completed']
    blocked_projects = [p for p in projects if p.status == 'Blocked']
    
    # Budget calculations - handle None values
    total_budget = sum([p.budget_allocated or 0 for p in projects])
    total_spent = sum([p.budget_spent or 0 for p in projects])
    budget_utilization = (total_spent / total_budget * 100) if total_budget > 0 else 0
    
    # Recent updates (last 7 days)
    week_ago = datetime.now() - timedelta(days=7)
    recent_updates = ProjectUpdate.query.join(Project)\
        .filter(Project.department_id == current_user.department_id)\
        .filter(ProjectUpdate.timestamp >= week_ago)\
        .order_by(ProjectUpdate.timestamp.desc())\
        .limit(10).all()
    
    # Projects requiring attention (no updates in 3+ days)
    three_days_ago = datetime.now() - timedelta(days=3)
    attention_projects = []
    for project in active_projects:
        last_update = ProjectUpdate.query.filter_by(project_id=project.id)\
            .order_by(ProjectUpdate.timestamp.desc()).first()
        if not last_update or last_update.timestamp < three_days_ago:
            attention_projects.append(project)
    
    dashboard_data = {
        'total_projects': total_projects,
        'active_projects': len(active_projects),
        'completed_projects': len(completed_projects),
        'blocked_projects': len(blocked_projects),
        'budget': {
            'allocated': float(total_budget),
            'spent': float(total_spent),
            'utilization': float(budget_utilization),
            'remaining': float(total_budget - total_spent)
        },
        'recent_updates': recent_updates,
        'attention_projects': attention_projects
    }
    
    return render_template('project_management/dashboard.html',
                         projects=projects,
                         dashboard_data=dashboard_data,
                         department=department)

@bp.route('/<int:project_id>/daily-update')
@login_required
def daily_update_form(project_id):
    """
    Daily Project Update Form
    """
    if current_user.role != 'department_admin':
        flash('Access denied. Department administrator privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    project = Project.query.get_or_404(project_id)
    
    if project.department_id != current_user.department_id:
        flash('You can only update projects in your department.', 'error')
        return redirect(url_for('project_management.project_dashboard'))
    
    # Get today's updates for this project
    today = date.today()
    today_updates = ProjectUpdate.query.filter(
        and_(
            ProjectUpdate.project_id == project_id,
            func.date(ProjectUpdate.timestamp) == today
        )
    ).order_by(ProjectUpdate.timestamp.desc()).all()
    
    # Get recent project history (last 7 days)
    week_ago = datetime.now() - timedelta(days=7)
    recent_history = ProjectUpdate.query.filter(
        and_(
            ProjectUpdate.project_id == project_id,
            ProjectUpdate.timestamp >= week_ago
        )
    ).order_by(ProjectUpdate.timestamp.desc()).all()
    
    return render_template('project_management/daily_update.html',
                         project=project,
                         today_updates=today_updates,
                         recent_history=recent_history)

@bp.route('/<int:project_id>/daily-update', methods=['POST'])
@login_required
def submit_daily_update(project_id):
    """
    Submit Daily Project Update
    """
    if current_user.role != 'department_admin':
        flash('Access denied. Department administrator privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    project = Project.query.get_or_404(project_id)
    
    if project.department_id != current_user.department_id:
        flash('You can only update projects in your department.', 'error')
        return redirect(url_for('project_management.project_dashboard'))
    
    # Get form data
    update_message = request.form.get('update_message', '').strip()
    update_type = request.form.get('update_type', 'progress')
    progress_percentage = request.form.get('progress_percentage')
    budget_spent_today = request.form.get('budget_spent_today')
    new_status = request.form.get('status')
    
    if not update_message:
        flash('Update message is required.', 'error')
        return redirect(url_for('project_management.daily_update_form', project_id=project_id))
    
    try:
        # Update project fields if provided
        if progress_percentage:
            project.progress_percentage = float(progress_percentage)
        
        if budget_spent_today:
            additional_spent = float(budget_spent_today)
            project.budget_spent += additional_spent
        
        if new_status and new_status != project.status:
            project.status = new_status
            update_type = 'status'
        
        project.updated_at = datetime.utcnow()
        
        # Create project update record
        project_update = ProjectUpdate(
            project_id=project_id,
            user_id=current_user.id,
            message=update_message,
            update_type=update_type,
            timestamp=datetime.utcnow()
        )
        
        db.session.add(project_update)
        db.session.commit()
        
        flash('Daily update submitted successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error submitting update: {str(e)}', 'error')
    
    return redirect(url_for('project_management.daily_update_form', project_id=project_id))

@bp.route('/<int:project_id>/report')
@login_required
def generate_project_report(project_id):
    """
    Generate HTML report for a project (can be printed as PDF)
    """
    if current_user.role != 'department_admin':
        flash('Access denied. Department administrator privileges required.', 'error')
        return redirect(url_for('dashboard.index'))
    
    project = Project.query.get_or_404(project_id)
    
    if project.department_id != current_user.department_id:
        flash('You can only generate reports for projects in your department.', 'error')
        return redirect(url_for('project_management.project_dashboard'))
    
    # Get project data
    budget_utilization = (project.budget_spent / project.budget_allocated * 100) if project.budget_allocated > 0 else 0
    remaining_budget = project.budget_allocated - project.budget_spent
    
    # Get daily spending data (last 30 days)
    thirty_days_ago = datetime.now() - timedelta(days=30)
    daily_updates = ProjectUpdate.query.filter(
        and_(
            ProjectUpdate.project_id == project_id,
            ProjectUpdate.timestamp >= thirty_days_ago
        )
    ).order_by(ProjectUpdate.timestamp.desc()).all()
    
    # Get recent updates
    recent_updates = ProjectUpdate.query.filter_by(project_id=project_id)\
        .order_by(ProjectUpdate.timestamp.desc())\
        .limit(15).all()
    
    # Calculate daily costs (simplified estimation)
    daily_costs = []
    if daily_updates:
        total_days = (datetime.now() - project.created_at).days or 1
        avg_daily_cost = project.budget_spent / total_days
        
        for update in daily_updates[:10]:  # Last 10 updates
            estimated_cost = avg_daily_cost if update.update_type in ['progress', 'budget'] else 0
            daily_costs.append({
                'date': update.timestamp.strftime('%Y-%m-%d'),
                'type': update.update_type.title(),
                'message': update.message,
                'estimated_cost': estimated_cost,
                'user': update.user.username
            })
    
    report_data = {
        'project': project,
        'budget_utilization': budget_utilization,
        'remaining_budget': remaining_budget,
        'daily_costs': daily_costs,
        'recent_updates': recent_updates,
        'generated_at': datetime.now(),
        'generated_by': current_user.username
    }
    
    return render_template('project_management/report.html', **report_data)

@bp.route('/<int:project_id>/updates/api')
@login_required
def get_project_updates_api(project_id):
    """
    API endpoint to get project updates for AJAX calls
    """
    if current_user.role != 'department_admin':
        return jsonify({'error': 'Access denied'}), 403
    
    project = Project.query.get_or_404(project_id)
    
    if project.department_id != current_user.department_id:
        return jsonify({'error': 'Access denied'}), 403
    
    updates = ProjectUpdate.query.filter_by(project_id=project_id)\
        .order_by(ProjectUpdate.timestamp.desc())\
        .limit(20).all()
    
    updates_data = []
    for update in updates:
        updates_data.append({
            'id': update.id,
            'message': update.message,
            'type': update.update_type,
            'timestamp': update.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'user': update.user.username
        })
    
    return jsonify({
        'updates': updates_data,
        'project': {
            'id': project.id,
            'name': project.name,
            'status': project.status,
            'progress': project.progress_percentage,
            'budget_spent': project.budget_spent,
            'budget_allocated': project.budget_allocated
        }
    })
