from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField, DateField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional, ValidationError
from flask_wtf.file import FileField, FileAllowed
from app.models import Role

def dut_email_domain_check(form, field):
    """Custom validator for DUT email domains"""
    if field.data:
        if not (field.data.endswith('@dut4life.ac.za') or field.data.endswith('@dut.ac.za')):
            raise ValidationError('Please use a valid DUT email address (@dut4life.ac.za or @dut.ac.za)')

def student_number_length_check(form, field):
    """Custom validator for student number length"""
    if form.role.data == Role.student.value and field.data:
        if len(field.data) != 8 or not field.data.startswith('22'):
            raise ValidationError('Student number must be 8 characters long and start with 22')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class SignupForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email(), dut_email_domain_check])
    role = SelectField('Role', choices=[(Role.student.value, 'Student'), (Role.lecturer.value, 'Lecturer')], 
                       validators=[DataRequired()])
    student_number = StringField('Student Number', validators=[Optional(), student_number_length_check])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField('Confirm Password', 
                                    validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')

class ProfileForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email', render_kw={'readonly': True})
    student_number = StringField('Student Number', render_kw={'readonly': True})
    password = PasswordField('New Password', validators=[Optional(), Length(min=8)])
    confirm_password = PasswordField('Confirm New Password', 
                                    validators=[EqualTo('password', message='Passwords must match')])
    submit = SubmitField('Update Profile')

class FacialDataForm(FlaskForm):
    face_image = FileField('Upload Face Image', validators=[
        FileAllowed(['jpg', 'png', 'jpeg'], 'Images only!')
    ])
    submit = SubmitField('Upload Image')

class AttendanceFilterForm(FlaskForm):
    class_id = SelectField('Class Session', coerce=int, validators=[Optional()])
    student_number = StringField('Student Number', validators=[Optional()])
    date_from = DateField('From Date', validators=[Optional()])
    date_to = DateField('To Date', validators=[Optional()])
    submit = SubmitField('Filter')

class MarksForm(FlaskForm):
    module_id = SelectField('Module', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Calculate Marks')