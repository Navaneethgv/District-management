from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.models.models import Project, Department
from app.database import db
from datetime import datetime
import uuid

bp = Blueprint('projects', __name__, url_prefix='/projects')

@bp.route('/')
@login_required
def index():
    # Filter projects based on user role
    if current_user.role == 'district_admin':
        projects = Project.query.all()
    elif current_user.role == 'department_admin':
        projects = Project.query.filter_by(department_id=current_user.department_id).all()
    else:
        # For data entry operators
        projects = Project.query.filter_by(department_id=current_user.department_id).all()
    
    return render_template('projects/index.html', projects=projects)

@bp.route('/new', methods=['GET', 'POST'])
@login_required
def new_project():
    if current_user.role not in ['district_admin', 'department_admin']:
        flash('You do not have permission to create projects', 'error')
        return redirect(url_for('projects.index'))

    if request.method == 'POST':
        try:
            project = Project(
                name=request.form['name'],
                unique_id=f"PRJ-{uuid.uuid4().hex[:8].upper()}",
                department_id=int(request.form['department_id']),
                start_date=datetime.strptime(request.form['start_date'], '%Y-%m-%d'),
                target_end_date=datetime.strptime(request.form['target_end_date'], '%Y-%m-%d'),
                budget_allocated=float(request.form['budget_allocated']),
                status='Not Started',
                latitude=float(request.form['latitude']) if request.form['latitude'] else None,
                longitude=float(request.form['longitude']) if request.form['longitude'] else None
            )
            db.session.add(project)
            db.session.commit()
            flash('Project created successfully', 'success')
            return redirect(url_for('projects.index'))
        except Exception as e:
            flash(f'Error creating project: {str(e)}', 'error')
            db.session.rollback()

    # Get departments based on user role
    if current_user.role == 'district_admin':
        departments = Department.query.all()
    elif current_user.department_id:
        # Get the specific department for department admin
        departments = [Department.query.get(current_user.department_id)]
    else:
        # Fallback to all departments if user has no specific department
        departments = Department.query.all()
    
    return render_template('projects/new.html', departments=departments)

@bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_project(id):
    project = Project.query.get_or_404(id)
    
    # Check permissions
    if current_user.role == 'data_operator' or \
       (current_user.role == 'department_admin' and project.department_id != current_user.department_id):
        flash('You do not have permission to edit this project', 'error')
        return redirect(url_for('projects.index'))

    if request.method == 'POST':
        try:
            project.name = request.form['name']
            project.department_id = int(request.form['department_id'])
            project.start_date = datetime.strptime(request.form['start_date'], '%Y-%m-%d')
            project.target_end_date = datetime.strptime(request.form['target_end_date'], '%Y-%m-%d')
            project.budget_allocated = float(request.form['budget_allocated'])
            project.budget_spent = float(request.form['budget_spent'])
            project.status = request.form['status']
            project.progress_percentage = float(request.form['progress_percentage'])
            project.latitude = float(request.form['latitude']) if request.form['latitude'] else None
            project.longitude = float(request.form['longitude']) if request.form['longitude'] else None
            
            db.session.commit()
            flash('Project updated successfully', 'success')
            return redirect(url_for('projects.index'))
        except Exception as e:
            flash(f'Error updating project: {str(e)}', 'error')
            db.session.rollback()

    # Get departments based on user role  
    if current_user.role == 'district_admin':
        departments = Department.query.all()
    elif current_user.department_id:
        departments = [Department.query.get(current_user.department_id)]
    else:
        departments = Department.query.all()
        
    return render_template('projects/edit.html', project=project, departments=departments)

@bp.route('/<int:id>')
@login_required
def view(id):
    project = Project.query.get_or_404(id)
    
    # Check if user has access to this project
    if current_user.role != 'district_admin' and project.department_id != current_user.department_id:
        flash('You do not have permission to view this project', 'error')
        return redirect(url_for('projects.index'))
        
    return render_template('projects/view.html', project=project)

@bp.route('/<int:id>/update-status', methods=['POST'])
@login_required
def update_status(id):
    project = Project.query.get_or_404(id)
    
    if current_user.role == 'data_operator' and project.department_id != current_user.department_id:
        flash('You do not have permission to update this project', 'error')
        return redirect(url_for('projects.index'))

    try:
        project.status = request.form['status']
        project.progress_percentage = float(request.form['progress_percentage'])
        project.updated_at = datetime.utcnow()
        
        db.session.commit()
        flash('Project status updated successfully', 'success')
    except Exception as e:
        flash(f'Error updating project status: {str(e)}', 'error')
        db.session.rollback()

    return redirect(url_for('projects.view', id=id))
