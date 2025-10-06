from app import create_app
from flask_login import FlaskLoginClient

app = create_app()
app.test_client_class = FlaskLoginClient
client = app.test_client()

print('Testing updated government login page...')
with app.app_context():
    with client:
        response = client.get('/auth/login')
        content = response.get_data(as_text=True)
        print(f'Status: {response.status_code}')
        print(f'Content length: {len(content)}')
        print(f'Contains government title: {"Government District Dashboard" in content}')
        print(f'Removed remember me: {"remember" not in content}')
        print(f'Removed register link: {"Register here" not in content}')
        print(f'Contains security notice: {"Government Security System" in content}')
        print(f'Contains secure login button: {"Secure Login" in content}')
