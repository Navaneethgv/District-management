from app import create_app
from flask_login import FlaskLoginClient

app = create_app()
app.test_client_class = FlaskLoginClient
client = app.test_client()

# Test different user roles
test_users = [
    ('admin@example.com', 'admin123', 'super_admin'),
    ('district@example.com', 'admin123', 'district_admin'),
    ('department@example.com', 'admin123', 'department_admin')
]

for email, password, expected_role in test_users:
    print(f'\nTesting {expected_role} user ({email}):')
    with app.app_context():
        with client:
            # Login
            response = client.post('/auth/login', data={'email': email, 'password': password})
            print(f'  Login status: {response.status_code}')

            if response.status_code == 302:
                # Get dashboard
                dashboard_response = client.get('/dashboard/')
                content = dashboard_response.get_data(as_text=True)
                print(f'  Dashboard status: {dashboard_response.status_code}')
                print(f'  Content length: {len(content)}')
                print(f'  Contains user role: {expected_role in content}')
                print(f'  Contains welcome message: {"Welcome back" in content}')
