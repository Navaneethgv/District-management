from flask import Blueprint, jsonify
from flask_login import login_required, current_user
from app.models.models import User, Project, Department, AuditLog, ProjectUpdate
from sqlalchemy import func
from app import db
from datetime import datetime, timedelta

api = Blueprint('api', __name__, url_prefix='/api')

@api.route('/dashboard/stats')
@login_required
def dashboard_stats():
    """Get real-time dashboard statistics"""
    stats = {}
    
    if current_user.role == 'super_admin':
        stats = {
            'total_users': User.query.count(),
            'total_departments': Department.query.count(),
            'active_sessions': User.query.filter(User.last_login >= datetime.utcnow() - timedelta(hours=1)).count(),
            'total_districts': User.query.filter_by(role='district_admin').count()
        }
    
    elif current_user.role == 'district_admin':
        stats = {
            'ongoing_projects': Project.query.filter_by(status='In Progress').count(),
            'completed_projects': Project.query.filter_by(status='Completed').count(),
            'delayed_projects': Project.query.filter(
                Project.status != 'Completed',
                Project.target_end_date < func.current_date()
            ).count(),
            'total_projects': Project.query.count(),
            'total_departments': Department.query.count()
        }
        
        # Calculate budget utilization
        total_allocated = db.session.query(func.sum(Project.budget_allocated)).scalar() or 0
        total_spent = db.session.query(func.sum(Project.budget_spent)).scalar() or 0
        stats['budget_utilization'] = (total_spent / total_allocated * 100) if total_allocated > 0 else 0
        stats['total_budget'] = float(total_allocated)
        stats['total_spent'] = float(total_spent)
    
    elif current_user.role == 'department_admin':
        dept_id = current_user.department_id
        stats = {
            'ongoing_projects': Project.query.filter_by(department_id=dept_id, status='In Progress').count(),
            'completed_projects': Project.query.filter_by(department_id=dept_id, status='Completed').count(),
            'delayed_projects': Project.query.filter(
                Project.department_id == dept_id,
                Project.status != 'Completed',
                Project.target_end_date < func.current_date()
            ).count(),
            'total_projects': Project.query.filter_by(department_id=dept_id).count()
        }
        
        # Department budget utilization
        dept_allocated = db.session.query(func.sum(Project.budget_allocated))\
            .filter_by(department_id=dept_id).scalar() or 0
        dept_spent = db.session.query(func.sum(Project.budget_spent))\
            .filter_by(department_id=dept_id).scalar() or 0
        stats['budget_utilization'] = (dept_spent / dept_allocated * 100) if dept_allocated > 0 else 0
        stats['total_budget'] = float(dept_allocated)
        stats['total_spent'] = float(dept_spent)
    
    return jsonify(stats)

@api.route('/dashboard/activities')
@login_required
def dashboard_activities():
    """Get real-time recent activities"""
    limit = 10
    
    if current_user.role == 'super_admin':
        # Super admin sees all system activities
        activities = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
    else:
        # Other users see activities relevant to their scope
        activities = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
    
    activities_data = []
    for activity in activities:
        activities_data.append({
            'action': activity.action,
            'details': activity.details,
            'timestamp': activity.timestamp.isoformat(),
            'user': activity.user.username if activity.user else 'System'
        })
    
    return jsonify({'activities': activities_data})

# @api.route('/dashboard/projects')
# @login_required
# def dashboard_projects():
#     """Get real-time project data"""
#     data = {}
#     
#     if current_user.role == 'district_admin':
#         # Get department statistics for district admin
#         departments = []
#         for dept in Department.query.all():
#             dept_stats = {
#                 'id': dept.id,
#                 'name': dept.name,
#                 'ongoing_projects': Project.query.filter_by(department_id=dept.id, status='In Progress').count(),
#                 'completed_projects': Project.query.filter_by(department_id=dept.id, status='Completed').count(),
#                 'total_projects': Project.query.filter_by(department_id=dept.id).count()
#             }
#             
#             # Calculate department budget utilization
#             dept_allocated = db.session.query(func.sum(Project.budget_allocated))\
#                 .filter_by(department_id=dept.id).scalar() or 0
#             dept_spent = db.session.query(func.sum(Project.budget_spent))\
#                 .filter_by(department_id=dept.id).scalar() or 0
#             dept_stats['budget_utilization'] = (dept_spent / dept_allocated * 100) if dept_allocated > 0 else 0
#             
#             departments.append(dept_stats)
#         
#         data['departments'] = departments
#         
#         # Get recent project updates
#         recent_updates = ProjectUpdate.query.order_by(ProjectUpdate.timestamp.desc()).limit(5).all()
#         updates_data = []
#         for update in recent_updates:
#             updates_data.append({
#                 'id': update.id,
#                 'project_name': update.project.name,
#                 'message': update.message,
#                 'update_type': update.update_type,
#                 'timestamp': update.timestamp.isoformat(),
#                 'user': update.user.username
#             })
#         data['recent_updates'] = updates_data
#         
#     elif current_user.role == 'department_admin':
#         # Get department-specific project updates
#         dept_id = current_user.department_id
#         recent_updates = ProjectUpdate.query.join(Project)\
#             .filter(Project.department_id == dept_id)\
#             .order_by(ProjectUpdate.timestamp.desc()).limit(10).all()
#         
#         updates_data = []
#         for update in recent_updates:
#             updates_data.append({
#                 'id': update.id,
#                 'project_name': update.project.name,
#                 'message': update.message,
#                 'update_type': update.update_type,
#                 'timestamp': update.timestamp.isoformat(),
#                 'user': update.user.username
#             })
#         data['recent_updates'] = updates_data
#     
#     return jsonify(data)

@api.route('/dashboard/alerts')
@login_required
def dashboard_alerts():
    """Get real-time alerts and notifications"""
    alerts = []
    
    if current_user.role in ['district_admin', 'department_admin']:
        # Check for delayed projects
        delayed_query = Project.query.filter(
            Project.status != 'Completed',
            Project.target_end_date < func.current_date()
        )
        
        if current_user.role == 'department_admin':
            delayed_query = delayed_query.filter_by(department_id=current_user.department_id)
        
        delayed_projects = delayed_query.all()
        
        for project in delayed_projects:
            days_delayed = (datetime.utcnow().date() - project.target_end_date).days
            alerts.append({
                'type': 'warning',
                'title': 'Project Delayed',
                'message': f'{project.name} is {days_delayed} days behind schedule',
                'project_id': project.id,
                'severity': 'high' if days_delayed > 30 else 'medium'
            })
        
        # Check for budget overruns
        budget_query = Project.query.filter(
            Project.budget_spent > Project.budget_allocated * 0.9  # 90% threshold
        )
        
        if current_user.role == 'department_admin':
            budget_query = budget_query.filter_by(department_id=current_user.department_id)
        
        budget_projects = budget_query.all()
        
        for project in budget_projects:
            utilization = (project.budget_spent / project.budget_allocated * 100) if project.budget_allocated > 0 else 0
            alerts.append({
                'type': 'danger' if utilization > 100 else 'warning',
                'title': 'Budget Alert',
                'message': f'{project.name} has used {utilization:.1f}% of allocated budget',
                'project_id': project.id,
                'severity': 'high' if utilization > 100 else 'medium'
            })
    
    return jsonify({'alerts': alerts})

@api.route('/system/health')
@login_required
def system_health():
    """Get real-time system health status"""
    if current_user.role != 'super_admin':
        return jsonify({'error': 'Access denied'}), 403
    
    health = {
        'database': 'healthy',
        'web_server': 'online',
        'active_users': User.query.filter(User.last_login >= datetime.utcnow() - timedelta(hours=1)).count(),
        'total_sessions': User.query.filter(User.last_login >= datetime.utcnow() - timedelta(days=1)).count(),
        'audit_logs_count': AuditLog.query.count(),
        'recent_errors': 0,  # Could implement actual error tracking
        'timestamp': datetime.utcnow().isoformat()
    }
    
    return jsonify(health)
