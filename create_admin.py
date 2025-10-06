from app import create_app, db
from app.models.models import User

def create_superuser():
    app = create_app()
    with app.app_context():
        # Check if superuser already exists
        if not User.query.filter_by(role='super_admin').first():
            admin = User(
                username='admin',
                email='admin@example.com',
                role='super_admin',
                is_active=True
            )
            admin.set_password('admin123')  # You should change this password
            db.session.add(admin)
            db.session.commit()
            print("Superuser created successfully!")
        else:
            print("Superuser already exists!")

if __name__ == '__main__':
    create_superuser()
