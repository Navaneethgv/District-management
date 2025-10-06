from app import create_app, db
from app.models.models import User, Department
from werkzeug.security import generate_password_hash

def init_db():
    app = create_app()
    with app.app_context():
        # Create tables
        db.create_all()

        # Check if super admin exists
        if not User.query.filter_by(role='super_admin').first():
            # Create super admin
            super_admin = User(
                username='superadmin',
                email='superadmin@district.gov.in',
                role='super_admin'
            )
            super_admin.set_password('change_this_password')
            db.session.add(super_admin)

            # Create default departments
            departments = [
                'Health',
                'Education',
                'Public Works',
                'Rural Development',
                'Revenue',
                'Agriculture',
                'Social Welfare'
            ]

            for dept_name in departments:
                dept = Department(name=dept_name)
                db.session.add(dept)

            db.session.commit()
            print("Database initialized with super admin and default departments")
        else:
            print("Database already initialized")

if __name__ == '__main__':
    init_db()
