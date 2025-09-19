from flask import jsonify, render_template, redirect, url_for, flash, request, send_file, make_response
from app import app, db
from app.models import User, Role, FacialData, ClassSession, Module, Attendance, AttendanceStatus, Assignment, Enrollment
from app.forms import LoginForm, SignupForm, ProfileForm, AttendanceFilterForm, MarksForm
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import os
from werkzeug.utils import secure_filename
from app.facial_recognition import capture_face, verify_face
from datetime import datetime, timezone, date
from config import Config
import base64
from sqlalchemy import func, extract
import calendar
from collections import defaultdict
import io
import csv

# Get the absolute path to the facial_data folder
BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
UPLOAD_FOLDER = os.path.join(BASE_DIR, Config.UPLOAD_FOLDER)
ALLOWED_EXTENSIONS = Config.ALLOWED_EXTENSIONS

# Make sure the upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/capture_face', methods=['POST'])
@login_required
def capture_face_route():
    if current_user.role != Role.student:
        flash('Only students can capture facial data.', 'danger')
        return redirect(url_for('profile'))
    
    if not current_user.student_number:
        flash('Student number is required for facial data capture.', 'danger')
        return redirect(url_for('profile'))
    
    # Capture face using webcam
    filename, message = capture_face(current_user.user_id, current_user.student_number, UPLOAD_FOLDER)
    
    if filename:
        # Check if user already has facial data
        existing_data = FacialData.query.filter_by(student_id=current_user.user_id).first()
        
        if existing_data:
            # Remove old image file if it exists and is different from new one
            if existing_data.image_path != filename:
                old_filepath = os.path.join(UPLOAD_FOLDER, existing_data.image_path)
                if os.path.exists(old_filepath):
                    os.remove(old_filepath)
            
            existing_data.image_path = filename
            existing_data.uploaded_at = datetime.now(timezone.utc).astimezone()
            db.session.commit()
            flash('Facial data updated successfully!', 'success')
        else:
            facial_data = FacialData(
                student_id=current_user.user_id,
                image_path=filename,
                uploaded_at=datetime.now(timezone.utc).astimezone()
            )
            db.session.add(facial_data)
            db.session.commit()
            flash('Facial data saved successfully!', 'success')
    else:
        flash(f'Failed to capture face: {message}', 'danger')
    
    return redirect(url_for('profile'))

@app.route('/upload_face', methods=['POST'])
@login_required
def upload_face_route():
    if current_user.role != Role.student:
        flash('Only students can upload facial data.', 'danger')
        return redirect(url_for('profile'))
    
    if not current_user.student_number:
        flash('Student number is required for facial data upload.', 'danger')
        return redirect(url_for('profile'))
    
    if 'face_image' not in request.files:
        flash('No file selected', 'danger')
        return redirect(url_for('profile'))
    
    file = request.files['face_image']
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(url_for('profile'))
    
    if file and allowed_file(file.filename):
        filename = f"student_{current_user.student_number}.jpg"
        filepath = os.path.join(UPLOAD_FOLDER, filename)

        file.save(filepath)
        
        # Verify the image contains a face
        is_valid, message = verify_face(filepath, current_user.student_number, UPLOAD_FOLDER)
        
        if is_valid:
            existing_data = FacialData.query.filter_by(student_id=current_user.user_id).first()
            
            if existing_data:
                if existing_data.image_path != filename:
                    old_filepath = os.path.join(UPLOAD_FOLDER, existing_data.image_path)
                    if os.path.exists(old_filepath):
                        os.remove(old_filepath)

                existing_data.image_path = filename
                existing_data.uploaded_at = datetime.now(timezone.utc).astimezone()
                db.session.commit()
                flash('Facial data updated successfully!', 'success')
            else:
                facial_data = FacialData(
                    student_id=current_user.user_id,
                    image_path=filename,
                    uploaded_at=datetime.now(timezone.utc).astimezone()
                )
                db.session.add(facial_data)
                db.session.commit()
                flash('Facial data saved successfully!', 'success')
        else:
            if os.path.exists(filepath):
                os.remove(filepath)
            flash(f'Invalid image: {message}', 'danger')
    else:
        flash('Invalid file type. Please upload PNG, JPG, or JPEG.', 'danger')
    
    return redirect(url_for('profile'))

@app.route('/view_face/<int:student_id>')
@login_required
def view_face(student_id):
    if current_user.role != Role.admin and current_user.user_id != student_id:
        flash('You do not have permission to view this image.', 'danger')
        return redirect(url_for('profile'))
    
    facial_data = FacialData.query.filter_by(student_id=student_id).first()
    if not facial_data:
        flash('No facial data found.', 'danger')
        return redirect(url_for('profile'))
    
    filepath = os.path.join(UPLOAD_FOLDER, facial_data.image_path)
    if not os.path.exists(filepath):
        flash('Image file not found.', 'danger')
        return redirect(url_for('profile'))
    
    return send_file(filepath, mimetype='image/jpeg')

@app.route('/get_face_image/<int:student_id>')
@login_required
def get_face_image(student_id):
    if current_user.role != Role.admin and current_user.user_id != student_id:
        return jsonify({'error': 'Permission denied'}), 403
    
    facial_data = FacialData.query.filter_by(student_id=student_id).first()
    if not facial_data:
        return jsonify({'error': 'No facial data found'}), 404
    
    filepath = os.path.join(UPLOAD_FOLDER, facial_data.image_path)
    if not os.path.exists(filepath):
        return jsonify({'error': 'Image file not found'}), 404

    try:
        with open(filepath, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
        return jsonify({'image': f"data:image/jpeg;base64,{encoded_string}"})
    except Exception as e:
        return jsonify({'error': f'Error reading image: {str(e)}'}), 500

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            
            # Redirect based on role
            if user.role == Role.admin:
                return redirect(next_page) if next_page else redirect(url_for('admin_dashboard'))
            elif user.role == Role.lecturer:
                return redirect(next_page) if next_page else redirect(url_for('lecturer_dashboard'))
            else:  # student
                return redirect(next_page) if next_page else redirect(url_for('student_dashboard'))
        else:
            flash('Login failed. Check your email and password.', 'danger')
    return render_template('login.html', form=form)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    form = SignupForm()
    if form.validate_on_submit():
        # Check if email already exists
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user:
            flash('Email already registered. Please login instead.', 'danger')
            return redirect(url_for('login'))
        
        # Create new user
        hashed_password = generate_password_hash(form.password.data)
        
        user = User(
            full_name=form.full_name.data,
            email=form.email.data,
            password_hash=hashed_password,
            role=Role(form.role.data)
        )
        
        # Add student number if role is student
        if form.role.data == Role.student.value:
            # Check if student number already exists
            existing_student = User.query.filter_by(student_number=form.student_number.data).first()
            if existing_student:
                flash('Student number already registered.', 'danger')
                return render_template('signup.html', form=form)
            user.student_number = form.student_number.data
        
        db.session.add(user)
        db.session.commit()
        
        flash('Account created successfully! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('signup.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != Role.admin:
        flash('Access denied. Admin privileges required.', 'danger')
        return redirect(url_for('home'))
    return render_template('admin_dashboard.html')

@app.route('/lecturer/dashboard')
@login_required
def lecturer_dashboard():
    if current_user.role != Role.lecturer:
        flash('Access denied. Lecturer privileges required.', 'danger')
        return redirect(url_for('home'))
    
    # Calculate stats
    total_classes = ClassSession.query.filter_by(lecturer_id=current_user.user_id).count()
    
    # Total unique students
    module_ids = [a.module_id for a in Assignment.query.filter_by(lecturer_id=current_user.user_id).all()]
    total_students = db.session.query(func.count(func.distinct(User.user_id))).join(Enrollment).filter(
        Enrollment.module_id.in_(module_ids), User.role == Role.student
    ).scalar()
    
    # Average attendance
    class_ids = [c.class_id for c in ClassSession.query.filter_by(lecturer_id=current_user.user_id).all()]
    total_possible = db.session.query(func.count(Attendance.attendance_id)).filter(
        Attendance.class_id.in_(class_ids)
    ).scalar()
    total_present = db.session.query(func.count(Attendance.attendance_id)).filter(
        Attendance.class_id.in_(class_ids), Attendance.attendance_status == AttendanceStatus.present
    ).scalar()
    avg_attendance = round((total_present / total_possible * 100) if total_possible > 0 else 0, 2)
    
    return render_template('lecturer_dashboard.html', total_classes=total_classes, total_students=total_students, avg_attendance=avg_attendance)

@app.route('/student/dashboard')
@login_required
def student_dashboard():
    if current_user.role != Role.student:
        flash('Access denied. Student privileges required.', 'danger')
        return redirect(url_for('home'))
    return render_template('student_dashboard.html')

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm()
    
    if form.validate_on_submit():
        # Update user information
        current_user.full_name = form.full_name.data
        
        # Only update password if provided
        if form.password.data:
            current_user.password_hash = generate_password_hash(form.password.data)
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))
    
    elif request.method == 'GET':
        form.full_name.data = current_user.full_name
        form.email.data = current_user.email
        if current_user.role == Role.student:
            form.student_number.data = current_user.student_number
    
    return render_template('profile.html', form=form)

@app.route('/lecturer/view_attendance', methods=['GET', 'POST'])
@login_required
def lecturer_view_attendance():
    if current_user.role != Role.lecturer:
        flash('Access denied. Lecturer privileges required.', 'danger')
        return redirect(url_for('home'))
    
    form = AttendanceFilterForm()
    lecturer_classes = ClassSession.query.filter_by(lecturer_id=current_user.user_id).order_by(ClassSession.class_date.desc()).all()
    form.class_id.choices = [(0, 'All Classes')] + [(c.class_id, f"{c.module.module_code} - {c.class_type.value} on {c.class_date}") for c in lecturer_classes]
    
    # Base query with single join to ClassSession
    query = Attendance.query.join(ClassSession, ClassSession.class_id == Attendance.class_id).filter(ClassSession.lecturer_id == current_user.user_id)
    
    if form.validate_on_submit():
        # Apply filters without redundant joins
        if form.class_id.data != 0:
            query = query.filter(Attendance.class_id == form.class_id.data)
        if form.student_number.data:
            student = User.query.filter_by(student_number=form.student_number.data, role=Role.student).first()
            if student:
                query = query.filter(Attendance.student_id == student.user_id)
            else:
                flash('Student not found.', 'warning')
        if form.date_from.data:
            query = query.filter(ClassSession.class_date >= form.date_from.data)
        if form.date_to.data:
            query = query.filter(ClassSession.class_date <= form.date_to.data)
        
        attendances = query.order_by(Attendance.timestamp.desc()).all()
    else:
        attendances = query.order_by(Attendance.timestamp.desc()).all()
    
    return render_template('view_attendance.html', form=form, attendances=attendances)

@app.route('/lecturer/allocate_marks', methods=['GET', 'POST'])
@login_required
def lecturer_allocate_marks():
    if current_user.role != Role.lecturer:
        flash('Access denied. Lecturer privileges required.', 'danger')
        return redirect(url_for('home'))
    
    form = MarksForm()
    assignments = Assignment.query.filter_by(lecturer_id=current_user.user_id).all()
    form.module_id.choices = [(a.module.module_id, f"{a.module.module_code} - {a.module.module_name}") for a in assignments]
    
    students_data = []
    module = None
    total_sessions = 0
    
    if form.validate_on_submit():
        module_id = form.module_id.data
        module = Module.query.get(module_id)
        
        # Get classes for this module taught by lecturer
        classes = ClassSession.query.filter_by(module_id=module_id, lecturer_id=current_user.user_id).all()
        total_sessions = len(classes)
        class_ids = [c.class_id for c in classes]
        
        # Get enrolled students
        enrollments = Enrollment.query.filter_by(module_id=module_id).all()
        
        for enrollment in enrollments:
            student = enrollment.student
            present_count = Attendance.query.filter(
                Attendance.student_id == student.user_id,
                Attendance.class_id.in_(class_ids),
                Attendance.attendance_status == AttendanceStatus.present
            ).count()
            percent = round((present_count / total_sessions * 100) if total_sessions > 0 else 0, 2)
            students_data.append({
                'student_number': student.student_number,
                'name': student.full_name,
                'present': present_count,
                'percent': percent,
                'warning': percent < 75
            })
    
    return render_template('allocate_marks.html', form=form, module=module, total_sessions=total_sessions, students_data=students_data)

@app.route('/lecturer/calendar')
@login_required
def lecturer_calendar():
    if current_user.role != Role.lecturer:
        flash('Access denied. Lecturer privileges required.', 'danger')
        return redirect(url_for('home'))
    
    today = date.today()
    year = request.args.get('year', today.year, type=int)
    month = request.args.get('month', today.month, type=int)
    
    # Handle month navigation
    if month < 1:
        month = 12
        year -= 1
    elif month > 12:
        month = 1
        year += 1
    
    cal = calendar.monthcalendar(year, month)
    
    # Get classes in this month
    classes = ClassSession.query.filter_by(lecturer_id=current_user.user_id).filter(
        extract('year', ClassSession.class_date) == year,
        extract('month', ClassSession.class_date) == month
    ).all()
    
    classes_by_day = defaultdict(list)
    for c in classes:
        classes_by_day[c.class_date.day].append(c)
    
    prev_month = month - 1
    prev_year = year
    next_month = month + 1
    next_year = year
    
    return render_template('calendar.html', cal=cal, year=year, month=month, month_name=calendar.month_name[month],
                           classes_by_day=classes_by_day, prev_month=prev_month, prev_year=prev_year,
                           next_month=next_month, next_year=next_year)