# routes.py - home, register, login, logout (shared by everyone)
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user, login_required
from emp_app.models import User, Examiner, Student
from emp_app.extensions import db

bp = Blueprint('main', __name__)


def go_to_dashboard():
    """Send each role to its own dashboard."""
    if current_user.role == 'Admin':
        return redirect(url_for('admin_routes.admin_dashboard'))
    if current_user.role == 'Examiner':
        return redirect(url_for('examiner_routes.examiner_dashboard'))
    return redirect(url_for('student_routes.student_dashboard'))


@bp.route('/')
def home():
    if current_user.is_authenticated:
        return go_to_dashboard()
    return render_template('home.html')


# --- Register (Student or Examiner only, never Admin) ---
@bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        name = request.form['name'].strip()
        role = request.form['role']

        # Step 1: check the input
        if role not in ('Student', 'Examiner'):
            flash('Choose Student or Examiner.', 'danger')
            return redirect(url_for('main.register'))
        if not username or not name or len(password) < 6:
            flash('Fill all fields. Password needs at least 6 characters.', 'danger')
            return redirect(url_for('main.register'))
        if User.query.filter_by(username=username).first():
            flash('That username is already taken.', 'danger')
            return redirect(url_for('main.register'))

        # Step 2: save the user, then the profile for that role
        user = User(username=username, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        if role == 'Student':
            db.session.add(Student(user_id=user.id, name=name, contact=request.form['contact']))
            flash('Registered! You can log in now.', 'success')
        else:
            db.session.add(Examiner(user_id=user.id, name=name, contact=request.form['contact'],
                                    department=request.form['department'], status='Pending'))
            flash('Registered! Wait for the admin to approve your account.', 'info')
        db.session.commit()
        return redirect(url_for('main.login'))
    return render_template('register.html')


# --- Login ---
@bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username'].strip()).first()
        if user is None or not user.check_password(request.form['password']):
            flash('Wrong username or password.', 'danger')
        elif user.role == 'Examiner' and user.examiner_profile.status != 'Approved':
            flash('Your examiner account is ' + user.examiner_profile.status + '. Ask the admin.', 'warning')
        else:
            login_user(user)
            return go_to_dashboard()
    return render_template('login.html')


@bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out.', 'info')
    return redirect(url_for('main.login'))
