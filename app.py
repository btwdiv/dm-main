from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
from datetime import datetime, timedelta
from bson import ObjectId
import io
import csv
import os
from dotenv import load_dotenv

load_dotenv()

from database import get_db
from models import User, Training, Evaluation, Resource, Booking
from forms import (
    RegistrationForm, LoginForm, TrainingForm, EvaluationForm, 
    ResourceForm, BookingForm
)
from utils import login_required_custom as login_required, role_required, get_user_context
from seed_data import seed_database

app = Flask(__name__)
app.config['SECRET_KEY'] = (
    os.getenv('secret_key')
    or os.getenv('SECRET_KEY')
    or 'drillmaster_secret_key_change_in_production_2026'
)
app.config['WTF_CSRF_ENABLED'] = False  # Temporarily disable CSRF for testing

# Graceful handling when MongoDB isn't reachable/configured.
@app.errorhandler(RuntimeError)
def handle_runtime_error(err):
    msg = str(err)
    if "Database not connected" in msg:
        return (
            "Database not connected. Set MONGO_URI (and DB_NAME) in your environment, "
            "and ensure MongoDB is reachable.",
            503,
        )
    raise err

def _db_unavailable(form_template=None, form=None):
    flash('Database is not connected. Set MONGO_URI/DB_NAME and make sure MongoDB is reachable.', 'danger')
    if form_template:
        return render_template(form_template, form=form), 503
    return 'Database not connected.', 503

# Initialize database connection and (optional) seed data.
# Seeding is intentionally opt-in to avoid side effects on import.
with app.app_context():
    if os.getenv("SEED_DB", "0") == "1" and get_db() is not None:
        seed_database()

# Helper function to convert ObjectId to string for JSON serialization
def json_serializable(data):
    if isinstance(data, dict):
        return {k: str(v) if isinstance(v, ObjectId) else json_serializable(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [json_serializable(item) for item in data]
    return data

@app.context_processor
def utility_processor():
    return dict(get_user=get_user_context, now=datetime.now())

# ============================================================
# Authentication Routes
# ============================================================

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        try:
            existing_user = User.find_by_email(form.email.data)
        except RuntimeError:
            return _db_unavailable('register.html', form)
        if existing_user:
            flash('Email already registered. Please login.', 'danger')
            return redirect(url_for('login'))
        
        try:
            existing_username = User.find_by_username(form.username.data)
        except RuntimeError:
            return _db_unavailable('register.html', form)
        if existing_username:
            flash('Username already taken. Please choose a different username.', 'danger')
            return render_template('register.html', form=form)
        
        try:
            User.create(
                username=form.username.data,
                email=form.email.data,
                password=form.password.data,
                role=form.role.data,
                full_name=form.full_name.data
            )
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            if 'duplicate key' in str(e).lower():
                if 'username' in str(e).lower():
                    flash('Username already taken. Please choose a different username.', 'danger')
                else:
                    flash('Email already registered. Please login.', 'danger')
            else:
                flash('Registration failed. Please try again.', 'danger')
            return render_template('register.html', form=form)
    
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if request.method == 'POST' and form.validate():
        try:
            user = User.find_by_email(form.email.data)
        except RuntimeError:
            return _db_unavailable('login.html', form)
        if user and User.check_password(user, form.password.data):
            session['user_id'] = str(user['_id'])
            session['user_role'] = user['role']
            session['user_name'] = user.get('full_name', user['username'])
            flash(f'Welcome back, {session["user_name"]}!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# ============================================================
# Dashboard Routes
# ============================================================

@app.route('/dashboard')
@login_required
def dashboard():
    try:
        user = User.find_by_id(session['user_id'])
    except RuntimeError:
        return _db_unavailable()
    if not user:
        session.clear()
        flash('User not found. Please login again.', 'danger')
        return redirect(url_for('login'))
    
    role = user['role']
    
    context = {'user': user}
    
    if role == 'admin':
        # Admin dashboard stats
        all_users = User.find_all()
        total_users = len(all_users)
        total_trainers = len(User.find_all(role='trainer'))
        total_trainees = len(User.find_all(role='trainee'))
        total_trainings = len(Training.find_all())
        total_resources = len(Resource.find_all())
        
        # Recent trainings
        recent_trainings = Training.find_all()[:5]
        
        context.update({
            'total_users': total_users,
            'total_trainers': total_trainers,
            'total_trainees': total_trainees,
            'total_trainings': total_trainings,
            'total_resources': total_resources,
            'recent_trainings': recent_trainings
        })
        return render_template('dashboard/admin_dashboard.html', **context)
    
    elif role == 'trainer':
        # Trainer dashboard
        trainings = Training.find_by_trainer(user['_id'])
        upcoming_trainings = [t for t in trainings if t['date'] >= datetime.now().date().isoformat()][:5]
        
        # Recent evaluations
        evaluations = Evaluation.find_by_trainer(user['_id'])
        
        context.update({
            'trainings': trainings,
            'upcoming_trainings': upcoming_trainings,
            'evaluations': evaluations[:10]
        })
        return render_template('dashboard/trainer_dashboard.html', **context)
    
    else:  # trainee
        # Trainee dashboard
        enrolled_trainings = Training.find_by_trainee(user['_id'])
        upcoming = [t for t in enrolled_trainings if t['date'] >= datetime.now().date().isoformat()][:5]
        
        stats = Evaluation.get_trainee_stats(user['_id'])
        evaluations = Evaluation.find_by_trainee(user['_id'])[:5]
        
        context.update({
            'enrolled_trainings': enrolled_trainings,
            'upcoming_trainings': upcoming,
            'stats': stats,
            'evaluations': evaluations
        })
        return render_template('dashboard/trainee_dashboard.html', **context)

# ============================================================
# Training Schedule Management
# ============================================================

@app.route('/training/calendar')
@login_required
def training_calendar():
    trainings = Training.find_all()
    return render_template('training/calendar.html', trainings=trainings)

@app.route('/training/create', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'trainer')
def create_training():
    form = TrainingForm()
    
    if form.validate_on_submit():
        # Check for conflicts
        conflict = Training.check_conflicts(
            form.date.data.isoformat(),
            form.time.data.strftime('%H:%M'),
            session['user_id'],
            form.location.data
        )
        
        if conflict:
            flash('Schedule conflict detected! Trainer or location is already booked.', 'danger')
        else:
            Training.create(
                title=form.title.data,
                description=form.description.data,
                date=form.date.data.isoformat(),
                time=form.time.data.strftime('%H:%M'),
                duration=form.duration.data,
                location=form.location.data,
                trainer_id=session['user_id'],
                max_participants=form.max_participants.data
            )
            flash('Training session created successfully!', 'success')
            return redirect(url_for('training_calendar'))
    
    return render_template('training/create_training.html', form=form)

@app.route('/training/<training_id>')
@login_required
def training_details(training_id):
    training = Training.find_by_id(training_id)
    if not training:
        flash('Training not found.', 'danger')
        return redirect(url_for('training_calendar'))
    
    trainer = User.find_by_id(training['trainer_id'])
    enrolled_trainees = []
    for t_id in training.get('enrolled_trainees', []):
        trainee = User.find_by_id(t_id)
        if trainee:
            enrolled_trainees.append(trainee)
    
    is_enrolled = session['user_id'] in [str(t) for t in training.get('enrolled_trainees', [])]
    
    return render_template('training/training_details.html', 
                         training=training, trainer=trainer, 
                         enrolled=enrolled_trainees, is_enrolled=is_enrolled)

@app.route('/training/<training_id>/edit', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'trainer')
def edit_training(training_id):
    training = Training.find_by_id(training_id)
    if not training:
        flash('Training not found.', 'danger')
        return redirect(url_for('training_calendar'))
    
    form = TrainingForm()
    
    if form.validate_on_submit():
        Training.update(training_id, {
            'title': form.title.data,
            'description': form.description.data,
            'date': form.date.data.isoformat(),
            'time': form.time.data.strftime('%H:%M'),
            'duration': form.duration.data,
            'location': form.location.data,
            'max_participants': form.max_participants.data
        })
        flash('Training updated successfully!', 'success')
        return redirect(url_for('training_details', training_id=training_id))
    
    # Pre-populate form
    form.title.data = training['title']
    form.description.data = training['description']
    form.location.data = training['location']
    form.max_participants.data = training.get('max_participants', 20)
    
    return render_template('training/edit_training.html', form=form, training=training)

@app.route('/training/<training_id>/enroll')
@login_required
@role_required('trainee')
def enroll_training(training_id):
    training = Training.find_by_id(training_id)
    if not training:
        flash('Training not found.', 'danger')
        return redirect(url_for('training_calendar'))
    
    if len(training.get('enrolled_trainees', [])) >= training.get('max_participants', 20):
        flash('Training is full!', 'warning')
    else:
        Training.enroll_trainee(training_id, session['user_id'])
        flash('Successfully enrolled in training!', 'success')
    
    return redirect(url_for('training_details', training_id=training_id))

@app.route('/training/<training_id>/cancel')
@login_required
@role_required('admin', 'trainer')
def cancel_training(training_id):
    Training.update(training_id, {'status': 'cancelled'})
    flash('Training cancelled.', 'info')
    return redirect(url_for('training_calendar'))

@app.route('/training/<training_id>/attendance', methods=['POST'])
@login_required
@role_required('admin', 'trainer')
def mark_attendance(training_id):
    trainee_id = request.form.get('trainee_id')
    present = request.form.get('present') == 'true'
    
    Training.mark_attendance(training_id, trainee_id, present)
    flash('Attendance marked!', 'success')
    return redirect(url_for('training_details', training_id=training_id))

# ============================================================
# Performance Tracking
# ============================================================

@app.route('/performance/trainees')
@login_required
@role_required('admin', 'trainer')
def list_trainees():
    trainees = User.find_all(role='trainee')
    return render_template('performance/trainees_list.html', trainees=trainees)

@app.route('/performance/evaluate/<trainee_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'trainer')
def evaluate_trainee(trainee_id):
    trainee = User.find_by_id(trainee_id)
    if not trainee:
        flash('Trainee not found.', 'danger')
        return redirect(url_for('list_trainees'))
    
    form = EvaluationForm()
    
    # Get trainings for this trainee
    trainings = Training.find_by_trainee(trainee_id)
    
    if form.validate_on_submit():
        training_id = request.form.get('training_id')
        skill_scores = {}
        
        if form.marksmanship.data:
            skill_scores['marksmanship'] = form.marksmanship.data
        if form.fitness.data:
            skill_scores['fitness'] = form.fitness.data
        if form.tactics.data:
            skill_scores['tactics'] = form.tactics.data
        
        Evaluation.create(
            training_id=training_id,
            trainee_id=trainee_id,
            trainer_id=session['user_id'],
            score=form.score.data,
            feedback=form.feedback.data,
            skill_scores=skill_scores
        )
        flash(f'Evaluation submitted for {trainee.get("full_name")}!', 'success')
        return redirect(url_for('trainee_performance', trainee_id=trainee_id))
    
    return render_template('performance/create_evaluation.html', 
                         form=form, trainee=trainee, trainings=trainings)

@app.route('/performance/<trainee_id>')
@login_required
def trainee_performance(trainee_id):
    trainee = User.find_by_id(trainee_id)
    if not trainee:
        flash('Trainee not found.', 'danger')
        return redirect(url_for('dashboard'))
    
    evaluations = Evaluation.find_by_trainee(trainee_id)
    stats = Evaluation.get_trainee_stats(trainee_id)
    
    # Get performance over time for chart
    scores_over_time = [{'date': e['created_at'].strftime('%Y-%m-%d'), 'score': e['score']} 
                        for e in evaluations[:10]]
    
    return render_template('performance/performance_dashboard.html',
                         trainee=trainee, evaluations=evaluations, 
                         stats=stats, scores_over_time=scores_over_time)

@app.route('/performance/my-performance')
@login_required
@role_required('trainee')
def my_performance():
    return trainee_performance(session['user_id'])

@app.route('/performance/reports', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'trainer')
def generate_reports():
    if request.method == 'POST':
        report_type = request.form.get('report_type')
        date_from = request.form.get('date_from')
        date_to = request.form.get('date_to')
        
        if report_type == 'performance':
            trainees = User.find_all(role='trainee')
            report_data = []
            for trainee in trainees:
                stats = Evaluation.get_trainee_stats(trainee['_id'])
                report_data.append({
                    'name': trainee.get('full_name'),
                    'average_score': stats['average'],
                    'total_evaluations': stats['total'],
                    'trend': stats['trend']
                })
            
            # Generate CSV
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['Name', 'Average Score', 'Total Evaluations', 'Trend'])
            for row in report_data:
                writer.writerow([row['name'], row['average_score'], row['total_evaluations'], row['trend']])
            
            output.seek(0)
            return send_file(
                io.BytesIO(output.getvalue().encode('utf-8')),
                mimetype='text/csv',
                as_attachment=True,
                download_name=f'performance_report_{datetime.now().strftime("%Y%m%d")}.csv'
            )
    
    return render_template('performance/reports.html')

# ============================================================
# Resource Management
# ============================================================

@app.route('/resources')
@login_required
def resource_inventory():
    resources = Resource.find_all()
    resource_types = ['weapons', 'vehicles', 'equipment', 'rooms']
    return render_template('resources/inventory.html', resources=resources, resource_types=resource_types)

@app.route('/resources/create', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def create_resource():
    form = ResourceForm()
    if form.validate_on_submit():
        Resource.create(
            name=form.name.data,
            resource_type=form.type.data,
            condition=form.condition.data,
            location=form.location.data,
            quantity=form.quantity.data,
            description=form.description.data
        )
        flash('Resource added to inventory!', 'success')
        return redirect(url_for('resource_inventory'))
    return render_template('resources/create_resource.html', form=form)

@app.route('/resources/<resource_id>/book', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'trainer')
def book_resource(resource_id):
    resource = Resource.find_by_id(resource_id)
    if not resource:
        flash('Resource not found.', 'danger')
        return redirect(url_for('resource_inventory'))
    
    form = BookingForm()
    
    # Get trainings for booking
    if session['user_role'] == 'admin':
        trainings = Training.find_all()
    else:
        trainings = Training.find_by_trainer(session['user_id'])
    
    if form.validate_on_submit():
        training_id = request.form.get('training_id')
        result, message = Booking.create(
            resource_id=resource_id,
            training_id=training_id,
            booked_by=session['user_id'],
            date=form.date.data.isoformat(),
            start_time=form.start_time.data.strftime('%H:%M'),
            end_time=form.end_time.data.strftime('%H:%M'),
            quantity=form.quantity.data
        )
        
        if result:
            flash('Resource booked successfully!', 'success')
            return redirect(url_for('resource_inventory'))
        else:
            flash(message, 'danger')
    
    return render_template('resources/resource_booking.html', form=form, resource=resource, trainings=trainings)

@app.route('/resources/<resource_id>/edit', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def edit_resource(resource_id):
    resource = Resource.find_by_id(resource_id)
    if not resource:
        flash('Resource not found.', 'danger')
        return redirect(url_for('resource_inventory'))
    
    form = ResourceForm()
    
    if form.validate_on_submit():
        Resource.update(resource_id, {
            'name': form.name.data,
            'type': form.type.data,
            'condition': form.condition.data,
            'location': form.location.data,
            'quantity': form.quantity.data,
            'description': form.description.data
        })
        flash('Resource updated!', 'success')
        return redirect(url_for('resource_inventory'))
    
    # Pre-populate form
    form.name.data = resource['name']
    form.type.data = resource['type']
    form.condition.data = resource['condition']
    form.location.data = resource['location']
    form.quantity.data = resource['quantity']
    form.description.data = resource.get('description', '')
    
    return render_template('resources/create_resource.html', form=form, resource=resource)

@app.route('/resources/<resource_id>/delete')
@login_required
@role_required('admin')
def delete_resource(resource_id):
    Resource.delete(resource_id)
    flash('Resource removed from inventory.', 'info')
    return redirect(url_for('resource_inventory'))

# ============================================================
# User Management
# ============================================================

@app.route('/users')
@login_required
@role_required('admin')
def manage_users():
    users = User.find_all()
    return render_template('users/manage_users.html', users=users)

@app.route('/users/<user_id>/delete')
@login_required
@role_required('admin')
def delete_user(user_id):
    User.delete(user_id)
    flash('User deleted.', 'info')
    return redirect(url_for('manage_users'))

@app.route('/users/<user_id>/role', methods=['POST'])
@login_required
@role_required('admin')
def change_user_role(user_id):
    new_role = request.form.get('role')
    User.update(user_id, {'role': new_role})
    flash('User role updated.', 'success')
    return redirect(url_for('manage_users'))

@app.route('/profile')
@login_required
def profile():
    user = User.find_by_id(session['user_id'])
    return render_template('users/profile.html', user=user)

@app.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    full_name = request.form.get('full_name')
    User.update(session['user_id'], {'full_name': full_name})
    session['user_name'] = full_name
    flash('Profile updated!', 'success')
    return redirect(url_for('profile'))

# ============================================================
# API Endpoints for AJAX
# ============================================================

@app.route('/api/calendar-events')
@login_required
def calendar_events():
    trainings = Training.find_all()
    events = []
    for training in trainings:
        events.append({
            'id': str(training['_id']),
            'title': training['title'],
            'start': training['date'],
            'description': training.get('description', ''),
            'location': training.get('location', '')
        })
    return jsonify(events)

@app.route('/api/check-availability')
@login_required
def check_availability():
    date = request.args.get('date')
    time = request.args.get('time')
    location = request.args.get('location')
    
    conflict = Training.check_conflicts(date, time, session['user_id'], location)
    return jsonify({'available': not conflict})

if __name__ == '__main__':
    # Production configuration
    debug_mode = os.getenv('DEBUG', 'False').lower() == 'true'
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    
    app.run(debug=debug_mode, host=host, port=port)