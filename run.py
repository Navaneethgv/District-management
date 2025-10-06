from app import create_app, db
from app.models.models import User, Department, Project, Document, AuditLog

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Department': Department,
        'Project': Project,
        'Document': Document,
        'AuditLog': AuditLog
    }

if __name__ == '__main__':
    app.run(
        host='127.0.0.1',
        port=5000,
        debug=True,
        use_debugger=True,
        use_reloader=True,
        threaded=True
    )
