"""
Coaching Institute Management System
Complete Flask Application - All Backend Code
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash,send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
from functools import wraps
import os
import json
import secrets

# ============================================================================
# FLASK APP CONFIGURATION
# ============================================================================

app = Flask(__name__)

# Secret key for sessions
app.secret_key = 'your-super-secret-key-change-this-in-production-kutty-coaching-2025'

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///coaching_institute.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Upload folder configuration
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'doc', 'docx'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Google OAuth Configuration (Replace with your credentials)
GOOGLE_CLIENT_ID = 'your-google-client-id.apps.googleusercontent.com'
GOOGLE_CLIENT_SECRET = 'your-google-client-secret'
GOOGLE_REDIRECT_URI = 'http://localhost:5000/auth/google/callback'

# Razorpay Configuration (Replace with your credentials)
RAZORPAY_KEY_ID = 'rzp_test_your_key_id'
RAZORPAY_KEY_SECRET = 'your_razorpay_secret'

# Tax Configuration
RAZORPAY_FEE_PERCENTAGE = 2.0  # 2% Razorpay fee
GST_PERCENTAGE = 18.0  # 18% GST

# Initialize database
db = SQLAlchemy(app)

# Create upload folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ============================================================================
# DATABASE MODELS
# ============================================================================

class User(db.Model):
    """User model for students and admins"""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(200))  # For email/password auth
    google_id = db.Column(db.String(100), unique=True)  # For Google OAuth
    role = db.Column(db.String(20), default='student')  # student or admin
    profile_picture = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Additional profile fields
    phone = db.Column(db.String(20))
    date_of_birth = db.Column(db.String(20))
    gender = db.Column(db.String(10))
    occupation = db.Column(db.String(50))
    address_line1 = db.Column(db.String(200))
    address_line2 = db.Column(db.String(200))
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    pincode = db.Column(db.String(10))
    country = db.Column(db.String(100), default='India')
    qualification = db.Column(db.String(50))
    college = db.Column(db.String(200))
    preparing_for = db.Column(db.String(50))

    # Relationships
    enrollments = db.relationship('Enrollment', backref='user', lazy=True, cascade='all, delete-orphan')
    exam_submissions = db.relationship('ExamSubmission', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Course(db.Model):
    """Course model"""
    __tablename__ = 'courses'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    thumbnail_url = db.Column(db.String(300))
    category = db.Column(db.String(50))  # Academic, Government Job
    sub_category = db.Column(db.String(50))  # TET, DSC, SSC, RRB, etc.
    original_price = db.Column(db.Float, default=0.0)
    display_price = db.Column(db.Float, default=0.0)  # Strike-through price
    tax_percentage = db.Column(db.Float, default=18.0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    subjects = db.relationship('Subject', backref='course', lazy=True, cascade='all, delete-orphan')
    enrollments = db.relationship('Enrollment', backref='course', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'thumbnail_url': self.thumbnail_url,
            'category': self.category,
            'sub_category': self.sub_category,
            'original_price': self.original_price,
            'display_price': self.display_price,
            'tax_percentage': self.tax_percentage,
            'is_active': self.is_active,
            'subject_count': len(self.subjects)
        }


class Subject(db.Model):
    """Subject model linked to courses"""
    __tablename__ = 'subjects'

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    order_index = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    contents = db.relationship('Content', backref='subject', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'order_index': self.order_index,
            'content_count': len(self.contents)
        }


class Content(db.Model):
    """Content model for videos, PDFs, descriptions"""
    __tablename__ = 'contents'

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    content_type = db.Column(db.String(20))  # video, pdf, description, image
    title = db.Column(db.String(200))
    content_url = db.Column(db.Text)  # YouTube link, PDF path, or text content
    order_index = db.Column(db.Integer, default=0)
    is_free = db.Column(db.Boolean, default=False)  # Free preview content
    duration = db.Column(db.Integer)  # Duration in seconds for videos
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    progress_records = db.relationship('Progress', backref='content', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'content_type': self.content_type,
            'title': self.title,
            'content_url': self.content_url,
            'order_index': self.order_index,
            'is_free': self.is_free,
            'duration': self.duration
        }


class Enrollment(db.Model):
    """Student enrollment in courses"""
    __tablename__ = 'enrollments'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    payment_id = db.Column(db.String(100))  # Razorpay payment ID
    amount_paid = db.Column(db.Float)
    enrolled_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    progress_records = db.relationship('Progress', backref='enrollment', lazy=True)


class Progress(db.Model):
    """Track student progress in courses"""
    __tablename__ = 'progress'

    id = db.Column(db.Integer, primary_key=True)
    enrollment_id = db.Column(db.Integer, db.ForeignKey('enrollments.id'), nullable=False)
    content_id = db.Column(db.Integer, db.ForeignKey('contents.id'), nullable=False)
    is_completed = db.Column(db.Boolean, default=False)
    last_watched_position = db.Column(db.Integer, default=0)  # Seconds for videos
    completed_at = db.Column(db.DateTime)


class Announcement(db.Model):
    """Announcements and notifications"""
    __tablename__ = 'announcements'

    id = db.Column(db.Integer, primary_key=True)
    announcement_type = db.Column(db.String(50))  # exam, result, admission, general
    title = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text)
    link_url = db.Column(db.String(500))
    date = db.Column(db.Date, nullable=False)
    is_featured = db.Column(db.Boolean, default=False)  # Show in ticker
    is_new = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'announcement_type': self.announcement_type,
            'title': self.title,
            'description': self.description,
            'link_url': self.link_url,
            'date': self.date.strftime('%d-%m-%Y'),
            'is_featured': self.is_featured,
            'is_new': self.is_new
        }


class Exam(db.Model):
    """Exam model for online and offline exams"""
    __tablename__ = 'exams'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    exam_type = db.Column(db.String(20))  # online or offline
    category = db.Column(db.String(50))  # TET, DSC, SSC, etc.
    duration_minutes = db.Column(db.Integer)
    total_marks = db.Column(db.Float, default=0.0)
    is_active = db.Column(db.Boolean, default=True)
    pdf_url = db.Column(db.String(300))  # For offline exams
    start_time = db.Column(db.DateTime)  # When exam becomes available
    end_time = db.Column(db.DateTime)  # When exam closes
    marks_per_question = db.Column(db.Float, default=1.0)  # Marks for correct answer
    negative_marks = db.Column(db.Float, default=0.0)  # Penalty for wrong answer
    passing_percentage = db.Column(db.Float, default=40.0)  # Minimum percentage to pass
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    questions = db.relationship('Question', backref='exam', lazy=True, cascade='all, delete-orphan')
    submissions = db.relationship('ExamSubmission', backref='exam', lazy=True)

    def is_available(self):
        """Check if exam is currently available"""
        if not self.is_active:
            return False
        # If end_time exists, check if exam has expired (compare naive datetimes)
        if self.end_time:
            now = datetime.utcnow()
            # Convert end_time to naive datetime if it has timezone info
            end_time = self.end_time.replace(tzinfo=None) if hasattr(self.end_time, 'tzinfo') and self.end_time.tzinfo else self.end_time
            if now > end_time:
                return False
        return True

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'exam_type': self.exam_type,
            'category': self.category,
            'duration_minutes': self.duration_minutes,
            'total_marks': self.total_marks,
            'is_active': self.is_active,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'passing_percentage': self.passing_percentage,
            'question_count': len(self.questions)
        }


class Question(db.Model):
    """Questions for exams"""
    __tablename__ = 'questions'

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    question_type = db.Column(db.String(20))  # MCQ, True-False, Descriptive
    option_a = db.Column(db.String(500))
    option_b = db.Column(db.String(500))
    option_c = db.Column(db.String(500))
    option_d = db.Column(db.String(500))
    correct_answer = db.Column(db.String(500))
    marks = db.Column(db.Integer, default=1)
    order_index = db.Column(db.Integer, default=0)


class ExamSubmission(db.Model):
    """Student exam submissions"""
    __tablename__ = 'exam_submissions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    answers = db.Column(db.Text)  # JSON string of answers
    score = db.Column(db.Integer)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    result = db.relationship('Result', backref='submission', uselist=False)


class Result(db.Model):
    """Published exam results"""
    __tablename__ = 'results'

    id = db.Column(db.Integer, primary_key=True)
    exam_submission_id = db.Column(db.Integer, db.ForeignKey('exam_submissions.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    score = db.Column(db.Integer)
    total_marks = db.Column(db.Integer)
    percentage = db.Column(db.Float)
    passed = db.Column(db.Boolean, default=False)
    rank = db.Column(db.Integer)
    published_at = db.Column(db.DateTime, default=datetime.utcnow)


class Blog(db.Model):
    """Blogs, events, and success stories"""
    __tablename__ = 'blogs'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text)
    author = db.Column(db.String(100))
    category = db.Column(db.String(50))  # events, success-stories
    images = db.Column(db.Text)  # JSON array of image URLs
    published_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'author': self.author,
            'category': self.category,
            'images': json.loads(self.images) if self.images else [],
            'published_at': self.published_at.strftime('%d-%m-%Y')
        }


class SiteSetting(db.Model):
    """Site settings"""
    __tablename__ = 'site_settings'

    id = db.Column(db.Integer, primary_key=True)
    setting_key = db.Column(db.String(100), unique=True, nullable=False)
    setting_value = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page', 'error')
            return redirect(url_for('login'))

        user = User.query.get(session['user_id'])
        if not user or user.role != 'admin':
            flash('Admin access required', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


def calculate_price_with_tax(original_price):
    """Calculate final price including all taxes"""
    razorpay_fee = original_price * (RAZORPAY_FEE_PERCENTAGE / 100)
    subtotal = original_price + razorpay_fee
    gst = subtotal * (GST_PERCENTAGE / 100)
    final_price = subtotal + gst

    return {
        'original_price': original_price,
        'razorpay_fee': razorpay_fee,
        'subtotal': subtotal,
        'gst': gst,
        'final_price': final_price
    }


# ============================================================================
# PUBLIC ROUTES
# ============================================================================

@app.route('/')
def index():
    """Landing page"""
    # Get current user if logged in
    current_user = None
    if 'user_id' in session:
        current_user = User.query.get(session['user_id'])

    # Get featured announcements for ticker
    ticker_announcements = Announcement.query.filter_by(is_featured=True).order_by(Announcement.date.desc()).limit(10).all()

    # Get upcoming/active exams from Exam model
    upcoming_exams = Exam.query.filter_by(is_active=True, exam_type='online').order_by(Exam.created_at.desc()).limit(10).all()

    # Get exam and notification announcements for section above footer
    # Exclude featured announcements since they already appear in the ticker
    exam_announcements = Announcement.query.filter(
        Announcement.announcement_type == 'exam',
        Announcement.is_featured == False
    ).order_by(Announcement.date.desc()).limit(10).all()
    notification_announcements = Announcement.query.filter(
        Announcement.announcement_type.in_(['result', 'admission', 'general']),
        Announcement.is_featured == False
    ).order_by(Announcement.date.desc()).limit(10).all()

    return render_template('index.html',
                         current_user=current_user,
                         ticker_announcements=ticker_announcements,
                         upcoming_exams=upcoming_exams,
                         exam_announcements=exam_announcements,
                         notification_announcements=notification_announcements)


@app.route('/login')
def login():
    """Login page"""
    return render_template('login.html')


@app.route('/register')
def register():
    """Register page"""
    return render_template('register.html')


@app.route('/courses')
def courses():
    """Courses listing page"""
    current_user = None
    if 'user_id' in session:
        current_user = User.query.get(session['user_id'])
    all_courses = Course.query.filter_by(is_active=True).all()
    return render_template('courses.html', courses=all_courses, current_user=current_user)


@app.route('/course/<int:course_id>')
def course_detail(course_id):
    """Course detail page"""
    course = Course.query.get_or_404(course_id)
    subjects = Subject.query.filter_by(course_id=course_id).order_by(Subject.order_index).all()

    # Check if user is enrolled
    is_enrolled = False
    if 'user_id' in session:
        enrollment = Enrollment.query.filter_by(user_id=session['user_id'], course_id=course_id).first()
        is_enrolled = enrollment is not None

    return render_template('course-detail.html', course=course, subjects=subjects, is_enrolled=is_enrolled)


@app.route('/announcements')
def announcements():
    """Announcements page"""
    current_user = None
    if 'user_id' in session:
        current_user = User.query.get(session['user_id'])
    all_announcements = Announcement.query.order_by(Announcement.date.desc()).all()
    return render_template('announcements.html', announcements=all_announcements, current_user=current_user)


@app.route('/exams')
def exams_page():
    """Exams page"""
    current_user = None
    if 'user_id' in session:
        current_user = User.query.get(session['user_id'])
    active_exams = Exam.query.filter_by(is_active=True).all()
    return render_template('exams.html', exams=active_exams, current_user=current_user)


@app.route('/profile')
def profile_page():
    """Institute profile page"""
    current_user = None
    if 'user_id' in session:
        current_user = User.query.get(session['user_id'])
    return render_template('profile.html', current_user=current_user)


@app.route('/blogs')
def blogs_page():
    """Blogs and events page"""
    current_user = None
    if 'user_id' in session:
        current_user = User.query.get(session['user_id'])
    all_blogs = Blog.query.order_by(Blog.published_at.desc()).all()
    return render_template('blogs.html', blogs=all_blogs, current_user=current_user)


# ============================================================================
# AUTHENTICATION ROUTES
# ============================================================================

@app.route('/auth/login', methods=['POST'])
def auth_login():
    """Handle login"""
    data = request.json
    email = data.get('email')
    password = data.get('password')

    user = User.query.filter_by(email=email).first()

    if user and user.check_password(password):
        session['user_id'] = user.id
        session['user_name'] = user.name
        session['user_role'] = user.role
        return jsonify({'success': True, 'role': user.role})

    return jsonify({'success': False, 'message': 'Invalid credentials'}), 401


@app.route('/auth/register', methods=['POST'])
def auth_register():
    """Handle registration"""
    data = request.json
    email = data.get('email')
    name = data.get('name')
    password = data.get('password')

    # Check if user already exists
    if User.query.filter_by(email=email).first():
        return jsonify({'success': False, 'message': 'Email already registered'}), 400

    # Create new user
    user = User(email=email, name=name, role='student')
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    session['user_id'] = user.id
    session['user_name'] = user.name
    session['user_role'] = user.role

    return jsonify({'success': True, 'role': user.role})


@app.route('/auth/google')
def auth_google():
    """Redirect to Google OAuth"""
    # This will be implemented with actual Google OAuth flow
    # For now, return a placeholder
    return redirect(GOOGLE_REDIRECT_URI)


@app.route('/auth/google/callback')
def auth_google_callback():
    """Handle Google OAuth callback"""
    # This will handle the Google OAuth response
    # For now, redirect to login
    flash('Google authentication will be configured with your credentials', 'info')
    return redirect(url_for('login'))


@app.route('/logout')
def logout():
    """Logout user - redirects to home with logout flag"""
    session.clear()
    return redirect('/?logout=success')


@app.route('/auth/logout')
def auth_logout():
    """Logout user via auth route - redirects to home with logout flag"""
    session.clear()
    return redirect('/?logout=success')


# ============================================================================
# STUDENT DASHBOARD ROUTES
# ============================================================================

@app.route('/student/dashboard')
@login_required
def student_dashboard():
    """Student dashboard"""
    user = User.query.get(session['user_id'])
    enrollments = Enrollment.query.filter_by(user_id=user.id).all()
    return render_template('student/dashboard.html', user=user, enrollments=enrollments)


@app.route('/student/course/<int:course_id>')
@login_required
def student_course_learning(course_id):
    """Course learning interface (Coursera style)"""
    # Check if student is enrolled
    enrollment = Enrollment.query.filter_by(user_id=session['user_id'], course_id=course_id).first()
    if not enrollment:
        flash('You are not enrolled in this course', 'error')
        return redirect(url_for('courses'))

    course = Course.query.get_or_404(course_id)
    subjects = Subject.query.filter_by(course_id=course_id).order_by(Subject.order_index).all()

    # Get progress for all content
    progress_data = {}
    for subject in subjects:
        for content in subject.contents:
            progress = Progress.query.filter_by(enrollment_id=enrollment.id, content_id=content.id).first()
            progress_data[content.id] = progress

    return render_template('student/course-learning.html', course=course, subjects=subjects,
                         enrollment=enrollment, progress_data=progress_data)


@app.route('/student/watchlist')
@login_required
def student_watchlist():
    """Student watchlist"""
    return render_template('student/watchlist.html')


@app.route('/student/exams')
@login_required
def student_exams():
    """Student exams and results"""
    user = User.query.get(session['user_id'])
    exam_submissions = ExamSubmission.query.filter_by(user_id=user.id).order_by(ExamSubmission.submitted_at.desc()).all()
    return render_template('student/exams.html', user=user, exam_submissions=exam_submissions)


@app.route('/student/notifications')
@login_required
def student_notifications():
    """Student notifications"""
    user = User.query.get(session['user_id'])
    # Get all announcements for notifications
    announcements = Announcement.query.order_by(Announcement.date.desc()).all()
    return render_template('student/notifications.html', user=user, announcements=announcements)


@app.route('/student/payments')
@login_required
def student_payments():
    """Student payment history"""
    user = User.query.get(session['user_id'])
    enrollments = Enrollment.query.filter_by(user_id=user.id).order_by(Enrollment.enrolled_at.desc()).all()
    return render_template('student/payments.html', user=user, enrollments=enrollments)


@app.route('/student/admissions')
@login_required
def student_admissions():
    """Student admissions"""
    user = User.query.get(session['user_id'])
    return render_template('student/admissions.html', user=user)


@app.route('/student/exam/<int:exam_id>')
@login_required
def student_take_exam(exam_id):
    """Take an exam"""
    user = User.query.get(session['user_id'])
    exam = Exam.query.get_or_404(exam_id)

    # Check if exam is available
    if not exam.is_available():
        flash('This exam is not currently available', 'error')
        return redirect(url_for('student_exams'))

    # Check if already submitted
    existing_submission = ExamSubmission.query.filter_by(
        user_id=user.id,
        exam_id=exam.id
    ).first()

    if existing_submission:
        return redirect(url_for('student_exam_result', exam_id=exam.id))

    # Convert questions to JSON-serializable format
    questions_data = [{
        'id': q.id,
        'question_text': q.question_text,
        'question_type': q.question_type,
        'option_a': q.option_a,
        'option_b': q.option_b,
        'option_c': q.option_c,
        'option_d': q.option_d,
        'correct_answer': q.correct_answer,
        'marks': q.marks,
        'order_index': q.order_index
    } for q in exam.questions]

    return render_template('student/exam-take.html', user=user, exam=exam, questions_json=questions_data)


@app.route('/student/exam/<int:exam_id>/result')
@login_required
def student_exam_result(exam_id):
    """View exam result"""
    user = User.query.get(session['user_id'])
    exam = Exam.query.get_or_404(exam_id)

    # Get submission
    submission = ExamSubmission.query.filter_by(
        user_id=user.id,
        exam_id=exam.id
    ).first()

    if not submission:
        flash('You have not taken this exam yet', 'error')
        return redirect(url_for('student_exams'))

    # Get result details from submission
    answers_data = json.loads(submission.answers) if submission.answers else {}

    result = {
        'score': submission.score,
        'total_marks': exam.total_marks,
        'percentage': (submission.score / exam.total_marks * 100) if exam.total_marks > 0 else 0,
        'passed': (submission.score / exam.total_marks * 100) >= exam.passing_percentage if exam.total_marks > 0 else False,
        'correct_count': answers_data.get('correct_count', 0),
        'wrong_count': answers_data.get('wrong_count', 0),
        'unanswered_count': answers_data.get('unanswered_count', 0)
    }

    return render_template('student/exam-result.html', user=user, exam=exam, result=result, submission=submission)


# ============================================================================
# PROFILE ROUTES
# ============================================================================

@app.route('/profile/settings')
@login_required
def profile_settings():
    """Profile settings page"""
    user = User.query.get(session['user_id'])
    return render_template('profile-settings.html', user=user, current_user=user)


@app.route('/api/profile/update', methods=['POST'])
@login_required
def api_update_profile():
    """Update user profile"""
    user = User.query.get(session['user_id'])
    data = request.json

    # Update profile fields
    user.name = data.get('name', user.name)
    user.phone = data.get('phone', user.phone)
    user.date_of_birth = data.get('date_of_birth', user.date_of_birth)
    user.gender = data.get('gender', user.gender)
    user.occupation = data.get('occupation', user.occupation)
    user.address_line1 = data.get('address_line1', user.address_line1)
    user.address_line2 = data.get('address_line2', user.address_line2)
    user.city = data.get('city', user.city)
    user.state = data.get('state', user.state)
    user.pincode = data.get('pincode', user.pincode)
    user.country = data.get('country', user.country)
    user.qualification = data.get('qualification', user.qualification)
    user.college = data.get('college', user.college)
    user.preparing_for = data.get('preparing_for', user.preparing_for)

    try:
        db.session.commit()
        return jsonify({'success': True, 'message': 'Profile updated successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/profile/change-password', methods=['POST'])
@login_required
def api_change_password():
    """Change user password"""
    user = User.query.get(session['user_id'])
    data = request.json

    current_password = data.get('current_password')
    new_password = data.get('new_password')
    confirm_password = data.get('confirm_password')

    # Validate
    if not current_password or not new_password or not confirm_password:
        return jsonify({'success': False, 'message': 'All fields are required'}), 400

    if new_password != confirm_password:
        return jsonify({'success': False, 'message': 'New passwords do not match'}), 400

    if len(new_password) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters'}), 400

    # Check current password
    if not user.check_password(current_password):
        return jsonify({'success': False, 'message': 'Current password is incorrect'}), 400

    # Update password
    user.set_password(new_password)

    try:
        db.session.commit()
        return jsonify({'success': True, 'message': 'Password changed successfully'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500


# ============================================================================
# STUDENT API ROUTES
# ============================================================================

@app.route('/api/progress', methods=['POST'])
@login_required
def api_update_progress():
    """Update student progress for content"""
    data = request.json

    enrollment_id = data.get('enrollment_id')
    content_id = data.get('content_id')
    is_completed = data.get('is_completed', False)

    # Verify enrollment belongs to current user
    enrollment = Enrollment.query.get_or_404(enrollment_id)
    if enrollment.user_id != session['user_id']:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403

    # Check if progress record exists
    progress = Progress.query.filter_by(
        enrollment_id=enrollment_id,
        content_id=content_id
    ).first()

    if progress:
        # Update existing progress
        progress.is_completed = is_completed
        if is_completed:
            progress.completed_at = datetime.utcnow()
    else:
        # Create new progress record
        progress = Progress(
            enrollment_id=enrollment_id,
            content_id=content_id,
            is_completed=is_completed,
            completed_at=datetime.utcnow() if is_completed else None
        )
        db.session.add(progress)

    db.session.commit()

    # Calculate overall course progress
    course = enrollment.course
    total_content = 0
    completed_content = 0

    for subject in course.subjects:
        for content in subject.contents:
            total_content += 1
            content_progress = Progress.query.filter_by(
                enrollment_id=enrollment_id,
                content_id=content.id,
                is_completed=True
            ).first()
            if content_progress:
                completed_content += 1

    progress_percentage = int((completed_content / total_content * 100)) if total_content > 0 else 0
    enrollment.progress = progress_percentage
    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Progress updated successfully',
        'progress_percentage': progress_percentage
    })


@app.route('/api/exam/submit', methods=['POST'])
@login_required
def api_submit_exam():
    """Submit exam and calculate score"""
    data = request.json
    user_id = session['user_id']
    exam_id = data['exam_id']
    answers = data['answers']

    exam = Exam.query.get_or_404(exam_id)

    # Check if already submitted
    existing = ExamSubmission.query.filter_by(user_id=user_id, exam_id=exam_id).first()
    if existing:
        return jsonify({'success': False, 'message': 'Exam already submitted'}), 400

    # Store submission with additional metadata
    answers_with_metadata = {
        'answers': answers,
        'correct_count': data.get('correct_count', 0),
        'wrong_count': data.get('wrong_count', 0),
        'unanswered_count': data.get('unanswered_count', 0)
    }

    submission = ExamSubmission(
        user_id=user_id,
        exam_id=exam_id,
        answers=json.dumps(answers_with_metadata),
        score=float(data['score'])
    )

    db.session.add(submission)
    db.session.commit()

    # Create result record
    result = Result(
        exam_submission_id=submission.id,
        user_id=user_id,
        exam_id=exam_id,
        score=int(data['score']),
        total_marks=int(data['total_marks']),
        percentage=float(data['percentage']),
        passed=(float(data['percentage']) >= exam.passing_percentage)
    )

    db.session.add(result)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Exam submitted successfully',
        'submission_id': submission.id,
        'result_id': result.id
    })


# ============================================================================
# ADMIN PANEL ROUTES
# ============================================================================

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """Admin dashboard"""
    stats = {
        'total_students': User.query.filter_by(role='student').count(),
        'total_courses': Course.query.count(),
        'total_enrollments': Enrollment.query.count(),
        'total_exams': Exam.query.count()
    }
    return render_template('admin/dashboard.html', stats=stats)


@app.route('/admin/courses')
@admin_required
def admin_courses():
    """Manage courses"""
    all_courses = Course.query.order_by(Course.created_at.desc()).all()
    return render_template('admin/courses.html', courses=all_courses)


@app.route('/admin/courses/create')
@admin_required
def admin_create_course():
    """Create new course page"""
    return render_template('admin/create-course.html')


@app.route('/admin/courses/<int:course_id>/edit')
@admin_required
def admin_edit_course(course_id):
    """Edit course page - dedicated page instead of modal"""
    course = Course.query.get_or_404(course_id)
    return render_template('admin/edit-course.html', course_id=course_id)


@app.route('/admin/announcements')
@admin_required
def admin_announcements():
    """Manage announcements"""
    all_announcements = Announcement.query.order_by(Announcement.created_at.desc()).all()
    return render_template('admin/announcements.html', announcements=all_announcements)


@app.route('/admin/exams')
@admin_required
def admin_exams():
    """Manage exams"""
    all_exams = Exam.query.order_by(Exam.created_at.desc()).all()
    return render_template('admin/exams.html', exams=all_exams)


@app.route('/admin/exam/<int:exam_id>/view')
@admin_required
def admin_exam_view(exam_id):
    """View exam details"""
    exam = Exam.query.get_or_404(exam_id)

    # Get submission statistics
    submissions = ExamSubmission.query.filter_by(exam_id=exam_id).all()
    total_submissions = len(submissions)

    if total_submissions > 0 and exam.total_marks > 0:
        avg_score = sum(s.score or 0 for s in submissions) / total_submissions
        pass_count = sum(1 for s in submissions if s.score and ((s.score / exam.total_marks * 100) >= exam.passing_percentage))
    else:
        avg_score = 0
        pass_count = 0

    # Convert questions to JSON-serializable format for the template
    questions_data = [{
        'id': q.id,
        'question_text': q.question_text,
        'question_type': q.question_type,
        'option_a': q.option_a,
        'option_b': q.option_b,
        'option_c': q.option_c,
        'option_d': q.option_d,
        'correct_answer': q.correct_answer,
        'marks': q.marks,
        'order_index': q.order_index
    } for q in exam.questions]

    stats = {
        'total_submissions': total_submissions,
        'avg_score': round(avg_score, 2),
        'pass_count': pass_count,
        'fail_count': total_submissions - pass_count
    }

    return render_template('admin/exam-view.html', exam=exam, questions=questions_data, stats=stats, submissions=submissions)


@app.route('/admin/blogs')
@admin_required
def admin_blogs():
    """Manage blogs"""
    all_blogs = Blog.query.order_by(Blog.published_at.desc()).all()
    return render_template('admin/blogs.html', blogs=all_blogs)


@app.route('/admin/students')
@admin_required
def admin_students():
    """View students"""
    all_students = User.query.filter_by(role='student').all()
    return render_template('admin/students.html', students=all_students)


# ============================================================================
# ADMIN API ROUTES
# ============================================================================

@app.route('/api/admin/course', methods=['POST'])
@admin_required
def api_create_course():
    """Create new course"""
    data = request.json

    course = Course(
        name=data['name'],
        description=data.get('description'),
        thumbnail_url=data.get('thumbnail_url'),
        category=data.get('category'),
        sub_category=data.get('sub_category'),
        original_price=float(data.get('original_price', 0)),
        display_price=float(data.get('display_price', 0)),
        tax_percentage=float(data.get('tax_percentage', 18)),
        is_active=data.get('is_active', True)
    )

    db.session.add(course)
    db.session.commit()

    # Create automatic notification for new course
    notification = Announcement(
        announcement_type='general',
        title=f'New Course Available: {course.name}',
        description=f'{course.description or ""}\n\nCategory: {course.category} - {course.sub_category}\nEnroll now and start learning!',
        link_url=f'/course/{course.id}',
        date=datetime.utcnow().date(),
        is_featured=True,
        is_new=True
    )
    db.session.add(notification)
    db.session.commit()

    return jsonify({'success': True, 'course_id': course.id, 'message': 'Course created and notification sent successfully'})


@app.route('/api/admin/course/<int:course_id>', methods=['PUT'])
@admin_required
def api_update_course(course_id):
    """Update course"""
    course = Course.query.get_or_404(course_id)
    data = request.json

    course.name = data.get('name', course.name)
    course.description = data.get('description', course.description)
    course.thumbnail_url = data.get('thumbnail_url', course.thumbnail_url)
    course.category = data.get('category', course.category)
    course.sub_category = data.get('sub_category', course.sub_category)
    course.original_price = float(data.get('original_price', course.original_price))
    course.display_price = float(data.get('display_price', course.display_price))
    course.is_active = data.get('is_active', course.is_active)

    db.session.commit()

    return jsonify({'success': True, 'message': 'Course updated successfully'})


@app.route('/api/admin/course/<int:course_id>', methods=['DELETE'])
@admin_required
def api_delete_course(course_id):
    """Delete course"""
    course = Course.query.get_or_404(course_id)
    db.session.delete(course)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Course deleted successfully'})


@app.route('/api/admin/course/<int:course_id>/details', methods=['GET'])
@admin_required
def api_get_course_details(course_id):
    """Get course details with subjects and content for editing"""
    course = Course.query.get_or_404(course_id)

    subjects_data = []
    for subject in course.subjects:
        content_data = []
        for content in subject.contents:
            content_data.append({
                'id': content.id,
                'title': content.title,
                'content_type': content.content_type,
                'content_url': content.content_url,
                'order_index': content.order_index
            })

        subjects_data.append({
            'id': subject.id,
            'name': subject.name,
            'description': subject.description,
            'order_index': subject.order_index,
            'contents': content_data
        })

    return jsonify({
        'success': True,
        'course': {
            'id': course.id,
            'name': course.name,
            'description': course.description,
            'thumbnail_url': course.thumbnail_url,
            'category': course.category,
            'sub_category': course.sub_category,
            'original_price': course.original_price,
            'display_price': course.display_price,
            'is_active': course.is_active,
            'subjects': subjects_data
        }
    })


@app.route('/api/admin/course/<int:course_id>/subjects', methods=['DELETE'])
@admin_required
def api_delete_course_subjects(course_id):
    """Delete all subjects for a course"""
    course = Course.query.get_or_404(course_id)

    # Delete all subjects (cascade will delete content)
    for subject in course.subjects:
        db.session.delete(subject)

    db.session.commit()

    return jsonify({'success': True, 'message': 'All subjects deleted successfully'})


@app.route('/api/admin/subject', methods=['POST'])
@admin_required
def api_create_subject():
    """Create new subject"""
    data = request.json

    subject = Subject(
        course_id=data['course_id'],
        name=data['name'],
        description=data.get('description'),
        order_index=data.get('order_index', 0)
    )

    db.session.add(subject)
    db.session.commit()

    return jsonify({'success': True, 'subject_id': subject.id, 'message': 'Subject created successfully'})


@app.route('/api/admin/content', methods=['POST'])
@admin_required
def api_create_content():
    """Add content to subject"""
    data = request.json

    content = Content(
        subject_id=data['subject_id'],
        content_type=data['content_type'],
        title=data['title'],
        content_url=data['content_url'],
        order_index=data.get('order_index', 0),
        is_free=data.get('is_free', False),
        duration=data.get('duration')
    )

    db.session.add(content)
    db.session.commit()

    return jsonify({'success': True, 'content_id': content.id, 'message': 'Content added successfully'})


@app.route('/api/admin/announcement', methods=['POST'])
@admin_required
def api_create_announcement():
    """Create announcement"""
    data = request.json

    announcement = Announcement(
        announcement_type=data.get('announcement_type', 'general'),
        title=data['title'],
        description=data.get('description'),
        link_url=data.get('link_url'),
        date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
        is_featured=data.get('is_featured', False),
        is_new=data.get('is_new', True)
    )

    db.session.add(announcement)
    db.session.commit()

    return jsonify({'success': True, 'announcement_id': announcement.id, 'message': 'Announcement created successfully'})


@app.route('/api/admin/announcement/<int:announcement_id>', methods=['DELETE'])
@admin_required
def api_delete_announcement(announcement_id):
    """Delete announcement"""
    announcement = Announcement.query.get_or_404(announcement_id)
    db.session.delete(announcement)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Announcement deleted successfully'})


@app.route('/api/admin/exam/create', methods=['POST'])
@admin_required
def api_create_online_exam():
    """Create online exam with questions and scheduling"""
    data = request.json

    # Parse datetime strings
    start_time = datetime.fromisoformat(data['start_time'].replace('Z', '+00:00')) if data.get('start_time') else None
    end_time = datetime.fromisoformat(data['end_time'].replace('Z', '+00:00')) if data.get('end_time') else None

    exam = Exam(
        title=data['title'],
        description=data.get('description'),
        exam_type='online',
        category=data.get('category'),
        duration_minutes=int(data['duration_minutes']),
        total_marks=float(data['total_marks']),
        start_time=start_time,
        end_time=end_time,
        marks_per_question=float(data.get('marks_per_question', 1)),
        negative_marks=float(data.get('negative_marks', 0)),
        passing_percentage=float(data.get('passing_percentage', 40)),
        is_active=True
    )

    db.session.add(exam)
    db.session.commit()

    # Add questions
    if 'questions' in data and len(data['questions']) > 0:
        for q_data in data['questions']:
            question = Question(
                exam_id=exam.id,
                question_text=q_data['question_text'],
                question_type=q_data.get('question_type', 'MCQ'),
                option_a=q_data.get('option_a', ''),
                option_b=q_data.get('option_b', ''),
                option_c=q_data.get('option_c', ''),
                option_d=q_data.get('option_d', ''),
                correct_answer=q_data['correct_answer'],
                marks=int(data.get('marks_per_question', 1)),
                order_index=q_data.get('order_index', 0)
            )
            db.session.add(question)
        db.session.commit()

    # Create automatic notification
    notification = Announcement(
        announcement_type='exam',
        title=f'New Exam Scheduled: {exam.title}',
        description=f'{exam.description or ""}\n\nDuration: {exam.duration_minutes} minutes\nTotal Marks: {exam.total_marks}\nStarts: {start_time.strftime("%d-%m-%Y %I:%M %p") if start_time else "Now"}\nEnds: {end_time.strftime("%d-%m-%Y %I:%M %p") if end_time else "N/A"}',
        link_url=f'/student/exam/{exam.id}',
        date=datetime.utcnow().date(),
        is_featured=True,
        is_new=True
    )
    db.session.add(notification)
    db.session.commit()

    return jsonify({'success': True, 'exam_id': exam.id, 'message': 'Exam created and notification sent successfully'})


@app.route('/api/admin/exam/create-offline', methods=['POST'])
@admin_required
def api_create_offline_exam():
    """Create offline exam with PDF upload"""
    # Handle multipart form data
    title = request.form.get('title')
    description = request.form.get('description')
    category = request.form.get('category')
    total_marks = request.form.get('total_marks', 0)

    # Handle PDF upload
    pdf_url = None
    if 'pdf_file' in request.files:
        file = request.files['pdf_file']
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            # Add timestamp to filename to make it unique
            timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
            filename = f"exam_{timestamp}_{filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            pdf_url = f'/static/uploads/{filename}'

    exam = Exam(
        title=title,
        description=description,
        exam_type='offline',
        category=category,
        total_marks=float(total_marks) if total_marks else 0,
        pdf_url=pdf_url,
        is_active=True
    )

    db.session.add(exam)
    db.session.commit()

    # Create automatic notification
    notification = Announcement(
        announcement_type='exam',
        title=f'New Practice Paper Available: {exam.title}',
        description=f'{exam.description or ""}\n\nCategory: {exam.category}\nDownload the PDF and practice!',
        link_url=pdf_url if pdf_url else '#',
        date=datetime.utcnow().date(),
        is_featured=True,
        is_new=True
    )
    db.session.add(notification)
    db.session.commit()

    return jsonify({'success': True, 'exam_id': exam.id, 'message': 'Offline exam created and notification sent successfully'})


@app.route('/api/admin/exam/<int:exam_id>/delete', methods=['DELETE'])
@admin_required
def api_delete_exam(exam_id):
    """Delete exam"""
    exam = Exam.query.get_or_404(exam_id)

    # Delete PDF file if it exists
    if exam.pdf_url:
        try:
            pdf_path = exam.pdf_url.replace('/static/', 'static/')
            if os.path.exists(pdf_path):
                os.remove(pdf_path)
        except Exception as e:
            print(f"Error deleting PDF: {e}")

    db.session.delete(exam)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Exam deleted successfully'})


# ============================================================================
# PAYMENT ROUTES
# ============================================================================

@app.route('/api/payment/create', methods=['POST'])
@login_required
def api_create_payment():
    """Create Razorpay payment order"""
    data = request.json
    course_id = data['course_id']

    course = Course.query.get_or_404(course_id)

    # Calculate price with taxes
    price_breakdown = calculate_price_with_tax(course.original_price)

    # For now, return payment details (Razorpay integration to be added)
    return jsonify({
        'success': True,
        'course_id': course.id,
        'course_name': course.name,
        'price_breakdown': price_breakdown,
        'razorpay_key': RAZORPAY_KEY_ID
    })


@app.route('/api/payment/verify', methods=['POST'])
@login_required
def api_verify_payment():
    """Verify payment and create enrollment"""
    data = request.json

    # Verify Razorpay signature (to be implemented)
    # For now, create enrollment directly

    enrollment = Enrollment(
        user_id=session['user_id'],
        course_id=data['course_id'],
        payment_id=data.get('payment_id', 'test_payment'),
        amount_paid=data.get('amount_paid', 0)
    )

    db.session.add(enrollment)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Enrollment successful', 'enrollment_id': enrollment.id})


# ============================================================================
# FILE UPLOAD ROUTES
# ============================================================================

@app.route('/api/upload', methods=['POST'])
@admin_required
def api_upload_file():
    """Upload file"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file provided'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'success': False, 'message': 'No file selected'}), 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Add timestamp to avoid conflicts
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
        filename = timestamp + filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        file_url = f'/static/uploads/{filename}'
        return jsonify({'success': True, 'file_url': file_url})

    return jsonify({'success': False, 'message': 'Invalid file type'}), 400


# ============================================================================
# API ROUTES FOR DATA FETCHING
# ============================================================================

@app.route('/api/courses')
def api_get_courses():
    """Get all courses"""
    courses = Course.query.filter_by(is_active=True).all()
    return jsonify([course.to_dict() for course in courses])


@app.route('/api/course/<int:course_id>')
def api_get_course(course_id):
    """Get single course with subjects"""
    course = Course.query.get_or_404(course_id)
    subjects = Subject.query.filter_by(course_id=course_id).order_by(Subject.order_index).all()

    course_data = course.to_dict()
    course_data['subjects'] = [subject.to_dict() for subject in subjects]

    return jsonify(course_data)


@app.route('/api/announcements')
def api_get_announcements():
    """Get all announcements"""
    announcements = Announcement.query.order_by(Announcement.date.desc()).all()
    return jsonify([ann.to_dict() for ann in announcements])


# ============================================================================
# INITIALIZE DATABASE
# ============================================================================

def init_db():
    """Initialize database with sample data"""
    with app.app_context():
        # Create tables
        db.create_all()

        # Check if admin exists
        admin = User.query.filter_by(email='admin@excellenceacademy.com').first()
        if not admin:
            # Create admin user
            admin = User(
                email='admin@excellenceacademy.com',
                name='Admin User',
                role='admin'
            )
            admin.set_password('admin123')  # Change this in production!
            db.session.add(admin)

            # Create sample announcements
            announcements_data = [
                {'title': 'AP MEGA DSC 2025 - Application Open', 'date': '2025-06-06', 'is_featured': True, 'is_new': True},
                {'title': 'RRB NTPC 2024 Tentative Vacancies Expected', 'date': '2025-04-01', 'is_featured': True, 'is_new': False},
                {'title': 'AP HIGH COURT 2025 Notification Released', 'date': '2025-05-07', 'is_featured': True, 'is_new': True},
                {'title': 'SSC Exam Calendar 2025 Published', 'date': '2025-02-04', 'is_featured': True, 'is_new': False},
            ]

            for ann_data in announcements_data:
                announcement = Announcement(
                    title=ann_data['title'],
                    date=datetime.strptime(ann_data['date'], '%Y-%m-%d').date(),
                    is_featured=ann_data['is_featured'],
                    is_new=ann_data['is_new']
                )
                db.session.add(announcement)

            db.session.commit()
            print("Database initialized with sample data!")
            print("Admin credentials: admin@excellenceacademy.com / admin123")


# ============================================================================
# RUN APPLICATION
# ============================================================================

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
