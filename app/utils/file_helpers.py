import os
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {
    'pdf', 'doc', 'docx', 'xls', 'xlsx',  # Documents
    'jpg', 'jpeg', 'png'                   # Images
}

def allowed_file(filename):
    """
    Check if the file extension is allowed
    """
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def create_unique_filename(original_filename):
    """
    Create a unique filename by adding a timestamp
    """
    from datetime import datetime
    
    filename = secure_filename(original_filename)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"{timestamp}_{filename}"

def ensure_upload_folder(project_id, base_folder):
    """
    Ensure the upload folder exists for a specific project
    """
    project_folder = os.path.join(base_folder, str(project_id))
    os.makedirs(project_folder, exist_ok=True)
    return project_folder

def get_file_size(file_path):
    """
    Get file size in MB
    """
    return os.path.getsize(file_path) / (1024 * 1024)  # Convert bytes to MB

def is_file_size_allowed(file_size_mb, max_size_mb=10):
    """
    Check if file size is within allowed limit
    Default max size is 10MB
    """
    return file_size_mb <= max_size_mb
