from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models.models import Department, User, Project
from app.database import db
from sqlalchemy import func

bp = Blueprint('departments', __name__, url_prefix='/departments')

@bp.route('/')
@login_required
def index():
    if current_user.role not in ['super_admin', 'district_admin']:
        flash('You do not have permission to view all departments', 'error')
        return redirect(url_for('dashboard.index'))
    
    departments = Department.query.all()
    
    # Get statistics for each department
    department_stats = {}
    for dept in departments:
        total_projects = Project.query.filter_by(department_id=dept.id).count()
        completed_projects = Project.query.filter_by(department_id=dept.id, status='Completed').count()
        ongoing_projects = Project.query.filter_by(department_id=dept.id, status='In Progress').count()
        blocked_projects = Project.query.filter_by(department_id=dept.id, status='Blocked').count()
        
        # Calculate budget utilization
        budget_stats = db.session.query(
            func.sum(Project.budget_allocated).label('total_allocated'),
            func.sum(Project.budget_spent).label('total_spent')
        ).filter_by(department_id=dept.id).first()
        
        total_allocated = float(budget_stats.total_allocated or 0)
        total_spent = float(budget_stats.total_spent or 0)
        budget_utilization = (total_spent / total_allocated * 100) if total_allocated > 0 else 0
        
        department_stats[dept.id] = {
            'total_projects': total_projects,
            'completed_projects': completed_projects,
            'ongoing_projects': ongoing_projects,
            'blocked_projects': blocked_projects,
            'budget_utilization': budget_utilization,
            'total_allocated': total_allocated,
            'total_spent': total_spent
        }
    
    return render_template('departments/index.html', 
                         departments=departments,
                         department_stats=department_stats)

@bp.route('/new', methods=['GET', 'POST'])
@login_required
def new_department():
    from app.models.models import District

    if current_user.role not in ['super_admin', 'district_admin']:
        flash('You do not have permission to create departments', 'error')
        return redirect(url_for('departments.index'))
    
    # Get available districts based on user role
    if current_user.role == 'district_admin':
        districts = District.query.filter_by(id=current_user.district_id).all()
    else:  # super_admin
        districts = District.query.all()

    if request.method == 'POST':
        try:
            # Validate district access
            district_id = int(request.form['district_id'])
            if current_user.role == 'district_admin' and district_id != current_user.district_id:
                flash('You can only create departments in your district', 'error')
                return render_template('departments/form.html', districts=districts)

            department = Department(
                name=request.form['name'],
                description=request.form['description'],
                district_id=district_id
            )
            db.session.add(department)
            db.session.commit()
            flash('Department created successfully', 'success')
            return redirect(url_for('departments.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating department: {str(e)}', 'error')
    
    return render_template('departments/form.html', districts=districts)

@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_department(id):
    if current_user.role != 'super_admin':
        flash('You do not have permission to edit departments', 'error')
        return redirect(url_for('departments.index'))
    
    department = Department.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            department.name = request.form['name']
            department.description = request.form['description']
            db.session.commit()
            flash('Department updated successfully', 'success')
            return redirect(url_for('departments.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating department: {str(e)}', 'error')
    
    return render_template('departments/form.html', department=department)

@bp.route('/<int:id>')
@login_required
def view_department(id):
    department = Department.query.get_or_404(id)
    
    if current_user.role not in ['super_admin', 'district_admin'] and \
       current_user.department_id != id:
        flash('You do not have permission to view this department', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Get department statistics
    total_projects = Project.query.filter_by(department_id=id).count()
    projects_by_status = {
        'Not Started': Project.query.filter_by(department_id=id, status='Not Started').count(),
        'In Progress': Project.query.filter_by(department_id=id, status='In Progress').count(),
        'Completed': Project.query.filter_by(department_id=id, status='Completed').count(),
        'Blocked': Project.query.filter_by(department_id=id, status='Blocked').count()
    }
    
    # Get budget utilization
    budget_stats = db.session.query(
        func.sum(Project.budget_allocated).label('total_allocated'),
        func.sum(Project.budget_spent).label('total_spent')
    ).filter_by(department_id=id).first()
    
    total_allocated = float(budget_stats.total_allocated or 0)
    total_spent = float(budget_stats.total_spent or 0)
    budget_utilization = (total_spent / total_allocated * 100) if total_allocated > 0 else 0
    
    # Get recent projects
    recent_projects = Project.query.filter_by(department_id=id)\
        .order_by(Project.updated_at.desc())\
        .limit(5).all()
    
    # Get department staff
    staff = User.query.filter_by(department_id=id).all()
    
    return render_template('departments/view.html',
                         department=department,
                         total_projects=total_projects,
                         projects_by_status=projects_by_status,
                         budget_utilization=budget_utilization,
                         total_allocated=total_allocated,
                         total_spent=total_spent,
                         recent_projects=recent_projects,
                         staff=staff)
