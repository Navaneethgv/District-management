from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.models.models import User, Department
from app.utils.decorators import role_required
from app.utils.email import send_email
from app.forms.user import UserCreateForm, UserEditForm
from app.database import db

users = Blueprint('users', __name__)

@users.route('/users')
@login_required
@role_required(['super_admin', 'district_admin', 'department_admin'])
def list_users():
    if current_user.role == 'department_admin':
        users_list = User.query.filter_by(department_id=current_user.department_id).all()
    else:
        users_list = User.query.all()
    return render_template('users/list.html', users=users_list)

@users.route('/users/new', methods=['GET', 'POST'])
@login_required
@role_required(['super_admin', 'district_admin', 'department_admin'])
def create_user():
    form = UserCreateForm()
    
    # Only super_admin and district_admin can assign to any department
    if current_user.role == 'department_admin':
        form.department_id.choices = [(current_user.department_id, 
            Department.query.get(current_user.department_id).name)]
    else:
        form.department_id.choices = [(d.id, d.name) for d in Department.query.all()]
    
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            department_id=form.department_id.data,
            role=form.role.data
        )
        user.set_password(form.password.data)
        
        db.session.add(user)
        db.session.commit()
        
        # Send welcome email
        send_email(
            subject='Welcome to District Administration Dashboard',
            recipients=[user.email],
            template='email/welcome',
            user=user,
            password=form.password.data
        )
        
        flash('User created successfully.', 'success')
        return redirect(url_for('users.list_users'))
    
    return render_template('users/create.html', form=form)

@users.route('/users/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@role_required(['super_admin', 'district_admin', 'department_admin'])
def edit_user(id):
    user = User.query.get_or_404(id)
    
    # Check permissions
    if current_user.role == 'department_admin':
        if user.department_id != current_user.department_id:
            flash('You do not have permission to edit this user.', 'error')
            return redirect(url_for('users.list_users'))
    
    form = UserEditForm(obj=user)
    
    # Handle department choices based on role
    if current_user.role == 'department_admin':
        form.department_id.choices = [(current_user.department_id, 
            Department.query.get(current_user.department_id).name)]
    else:
        form.department_id.choices = [(d.id, d.name) for d in Department.query.all()]
    
    if form.validate_on_submit():
        user.username = form.username.data
        user.email = form.email.data
        user.department_id = form.department_id.data
        
        # Only super_admin can change roles
        if current_user.role == 'super_admin':
            user.role = form.role.data
        
        if form.password.data:
            user.set_password(form.password.data)
        
        db.session.commit()
        
        flash('User updated successfully.', 'success')
        return redirect(url_for('users.list_users'))
    
    return render_template('users/edit.html', form=form, user=user)

@users.route('/users/<int:id>/delete', methods=['POST'])
@login_required
@role_required(['super_admin', 'district_admin'])
def delete_user(id):
    user = User.query.get_or_404(id)
    
    # Prevent self-deletion and super_admin deletion
    if user.id == current_user.id:
        flash('You cannot delete your own account.', 'error')
        return redirect(url_for('users.list_users'))
    
    if user.role == 'super_admin':
        flash('Super admin users cannot be deleted.', 'error')
        return redirect(url_for('users.list_users'))
    
    db.session.delete(user)
    db.session.commit()
    
    flash('User deleted successfully.', 'success')
    return redirect(url_for('users.list_users'))
