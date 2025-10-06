from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError
from app.models.models import User

class UserCreateForm(FlaskForm):
    username = StringField('Username', 
        validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('Email',
        validators=[DataRequired(), Email()])
    password = PasswordField('Password',
        validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password',
        validators=[DataRequired(), EqualTo('password')])
    department_id = SelectField('Department', coerce=int)
    role = SelectField('Role',
        choices=[
            ('data_operator', 'Data Operator'),
            ('department_admin', 'Department Admin'),
            ('district_admin', 'District Admin')
        ])
    submit = SubmitField('Create User')
    
    def validate_username(self, field):
        if User.query.filter_by(username=field.data).first():
            raise ValidationError('Username already exists.')
    
    def validate_email(self, field):
        if User.query.filter_by(email=field.data).first():
            raise ValidationError('Email already registered.')

class UserEditForm(FlaskForm):
    username = StringField('Username',
        validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('Email',
        validators=[DataRequired(), Email()])
    password = PasswordField('New Password',
        validators=[Length(min=6)])
    confirm_password = PasswordField('Confirm New Password',
        validators=[EqualTo('password')])
    department_id = SelectField('Department', coerce=int)
    role = SelectField('Role',
        choices=[
            ('data_operator', 'Data Operator'),
            ('department_admin', 'Department Admin'),
            ('district_admin', 'District Admin')
        ])
    submit = SubmitField('Update User')
    
    def __init__(self, original_username=None, *args, **kwargs):
        super(UserEditForm, self).__init__(*args, **kwargs)
        self.original_username = original_username
    
    def validate_username(self, field):
        if field.data != self.original_username:
            if User.query.filter_by(username=field.data).first():
                raise ValidationError('Username already exists.')
