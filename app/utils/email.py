from flask import render_template
from flask_mail import Message
from app import mail
from threading import Thread

def send_async_email(app, msg):
    with app.app_context():
        mail.send(msg)

def send_email(subject, recipients, template, **kwargs):
    """
    Send email using a template
    """
    from app import app
    
    msg = Message(subject, recipients=recipients)
    msg.html = render_template(f'{template}.html', **kwargs)
    msg.body = render_template(f'{template}.txt', **kwargs)
    
    Thread(target=send_async_email, args=(app, msg)).start()
