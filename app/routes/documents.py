from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, send_from_directory
from flask_login import login_required, current_user
from app.models.models import Document, Project, AuditLog
from app.database import db
from werkzeug.utils import secure_filename
import os
from datetime import datetime
import uuid

bp = Blueprint('documents', __name__, url_prefix='/documents')

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'jpg', 'jpeg', 'png'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def generate_unique_filename(original_filename):
    """Generate a unique filename while preserving the original extension."""
    ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
    return f"{uuid.uuid4().hex[:16]}.{ext}"

@bp.route('/upload/<int:project_id>', methods=['POST'])
@login_required
def upload(project_id):
    project = Project.query.get_or_404(project_id)
    
    # Check permissions
    if current_user.role not in ['district_admin', 'department_admin'] and \
       (current_user.role == 'data_operator' and current_user.department_id != project.department_id):
        flash('You do not have permission to upload documents', 'error')
        return redirect(url_for('projects.view_project', id=project_id))

    if 'file' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('projects.view_project', id=project_id))
    
    file = request.files['file']
    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('projects.view_project', id=project_id))
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        unique_filename = generate_unique_filename(filename)
        
        # Create upload directory if it doesn't exist
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], str(project_id))
        os.makedirs(upload_dir, exist_ok=True)
        
        file_path = os.path.join(upload_dir, unique_filename)
        file.save(file_path)
        
        # Create document record
        document = Document(
            project_id=project_id,
            file_name=filename,
            file_path=os.path.join(str(project_id), unique_filename),
            document_type=request.form.get('document_type', 'other'),
            uploaded_by=current_user.id
        )
        db.session.add(document)
        
        # Create audit log
        log = AuditLog(
            user_id=current_user.id,
            action='upload_document',
            details=f'Uploaded document {filename} for project {project.name}'
        )
        db.session.add(log)
        
        db.session.commit()
        flash('Document uploaded successfully', 'success')
    else:
        flash('Invalid file type. Allowed types: ' + ', '.join(ALLOWED_EXTENSIONS), 'error')
    
    return redirect(url_for('projects.view_project', id=project_id))

@bp.route('/<int:id>')
@login_required
def download(id):
    document = Document.query.get_or_404(id)
    project = Project.query.get(document.project_id)
    
    # Check permissions
    if current_user.role != 'district_admin' and \
       current_user.department_id != project.department_id:
        flash('You do not have permission to download this document', 'error')
        return redirect(url_for('projects.view_project', id=project.id))
    
    # Create audit log
    log = AuditLog(
        user_id=current_user.id,
        action='download_document',
        details=f'Downloaded document {document.file_name} from project {project.name}'
    )
    db.session.add(log)
    db.session.commit()
    
    return send_from_directory(
        current_app.config['UPLOAD_FOLDER'],
        document.file_path,
        as_attachment=True,
        download_name=document.file_name
    )

@bp.route('/<int:id>/delete', methods=['POST'])
@login_required
def delete(id):
    document = Document.query.get_or_404(id)
    project = Project.query.get(document.project_id)
    
    # Check permissions
    if current_user.role not in ['district_admin', 'department_admin']:
        flash('You do not have permission to delete documents', 'error')
        return redirect(url_for('projects.view_project', id=project.id))
    
    try:
        # Delete file from filesystem
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], document.file_path)
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # Create audit log
        log = AuditLog(
            user_id=current_user.id,
            action='delete_document',
            details=f'Deleted document {document.file_name} from project {project.name}'
        )
        db.session.add(log)
        
        # Delete database record
        db.session.delete(document)
        db.session.commit()
        
        flash('Document deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting document: {str(e)}', 'error')
    
    return redirect(url_for('projects.view_project', id=project.id))

@bp.route('/project/<int:project_id>')
@login_required
def project_documents(project_id):
    project = Project.query.get_or_404(project_id)
    
    # Check permissions
    if current_user.role != 'district_admin' and \
       current_user.department_id != project.department_id:
        flash('You do not have permission to view these documents', 'error')
        return redirect(url_for('projects.index'))
    
    documents = Document.query.filter_by(project_id=project_id)\
        .order_by(Document.uploaded_at.desc()).all()
    
    return render_template('documents/list.html',
                         project=project,
                         documents=documents)
