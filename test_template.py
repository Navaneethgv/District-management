from app import create_app

app = create_app()

with app.app_context():
    from flask import render_template
    try:
        result = render_template('auth/login.html')
        print('Template rendered successfully!')
        print('Content length:', len(result))
        print('First 200 characters:')
        print(result[:200])
    except Exception as e:
        print('Error rendering template:', str(e))
