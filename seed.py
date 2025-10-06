from app import create_app, db
from app.models.models import User, Department

def seed_data():
    app = create_app()
    with app.app_context():
        # Create default departments
        departments = [
            Department(name='Education', description='Education Department'),
            Department(name='Health', description='Health Department'),
            Department(name='Public Works', description='Public Works Department'),
        ]
        
        for dept in departments:
            if not Department.query.filter_by(name=dept.name).first():
                db.session.add(dept)
        
        # Create a super admin user
        if not User.query.filter_by(email='admin@example.com').first():
            admin = User(
                username='admin',
                email='admin@example.com',
                role='super_admin',
                is_active=True
            )
            admin.set_password('admin123')  # Set a default password
            db.session.add(admin)
        
        # Create a test district admin
        if not User.query.filter_by(email='district@example.com').first():
            district_admin = User(
                username='district_admin',
                email='district@example.com',
                role='district_admin',
                is_active=True
            )
            district_admin.set_password('district123')
            db.session.add(district_admin)
        
        # Create a test department admin
        if not User.query.filter_by(email='department@example.com').first():
            dept_admin = User(
                username='dept_admin',
                email='department@example.com',
                role='department_admin',
                is_active=True,
                department_id=1  # Link to Education department
            )
            dept_admin.set_password('department123')
            db.session.add(dept_admin)
        
        db.session.commit()
        print("Test data has been seeded successfully!")

if __name__ == '__main__':
    seed_data()
