from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, TextAreaField, IntegerField, DateField, TimeField, FloatField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, NumberRange, Optional

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=50)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    full_name = StringField('Full Name', validators=[DataRequired(), Length(max=100)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    role = SelectField('Role', choices=[('trainee', 'Trainee'), ('trainer', 'Trainer')])
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class TrainingForm(FlaskForm):
    title = StringField('Training Title', validators=[DataRequired(), Length(max=100)])
    description = TextAreaField('Description', validators=[DataRequired()])
    date = DateField('Date', validators=[DataRequired()])
    time = TimeField('Time', validators=[DataRequired()])
    duration = IntegerField('Duration (minutes)', validators=[DataRequired(), NumberRange(min=15, max=480)])
    location = StringField('Location', validators=[DataRequired(), Length(max=200)])
    max_participants = IntegerField('Max Participants', validators=[DataRequired(), NumberRange(min=1, max=100)])

class EvaluationForm(FlaskForm):
    score = FloatField('Score (1-10)', validators=[DataRequired(), NumberRange(min=1, max=10)])
    feedback = TextAreaField('Feedback', validators=[DataRequired()])
    marksmanship = FloatField('Marksmanship Score', validators=[Optional(), NumberRange(min=0, max=10)])
    fitness = FloatField('Fitness Score', validators=[Optional(), NumberRange(min=0, max=10)])
    tactics = FloatField('Tactics Score', validators=[Optional(), NumberRange(min=0, max=10)])

class ResourceForm(FlaskForm):
    name = StringField('Resource Name', validators=[DataRequired(), Length(max=100)])
    type = SelectField('Resource Type', choices=[
        ('weapons', 'Weapons'),
        ('vehicles', 'Vehicles'),
        ('equipment', 'Equipment'),
        ('rooms', 'Rooms')
    ])
    condition = SelectField('Condition', choices=[
        ('excellent', 'Excellent'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('poor', 'Poor'),
        ('damaged', 'Damaged')
    ])
    location = StringField('Location', validators=[DataRequired(), Length(max=200)])
    quantity = IntegerField('Quantity', validators=[DataRequired(), NumberRange(min=1)])
    description = TextAreaField('Description', validators=[Optional()])

class BookingForm(FlaskForm):
    date = DateField('Date', validators=[DataRequired()])
    start_time = TimeField('Start Time', validators=[DataRequired()])
    end_time = TimeField('End Time', validators=[DataRequired()])
    quantity = IntegerField('Quantity', validators=[DataRequired(), NumberRange(min=1)])

class GoalForm(FlaskForm):
    description = TextAreaField('Goal Description', validators=[DataRequired()])
    target_score = FloatField('Target Score (1-10)', validators=[DataRequired(), NumberRange(min=1, max=10)])
    deadline = DateField('Deadline', validators=[DataRequired()])