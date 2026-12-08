# admin_routes.py - everything the Admin can do
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import or_, false
from emp_app.models import (User, Course, Exam, Rubric, Examiner, Student, Slot, Booking, Mark)
from emp_app.extensions import db, role_required

bp = Blueprint('admin_routes', __name__, url_prefix='/admin')

EXAM_TYPES = ['Viva', 'Practical', 'Project Demo', 'Assessment']
EXAM_STATUSES = ['Draft', 'Slot Creation', 'Booking Open', 'Closed', 'Completed']


# --- 1. Dashboard ---
@bp.route('/dashboard')
@role_required('Admin')
def admin_dashboard():
    counts = {
        'Courses': Course.query.count(),
        'Examinations': Exam.query.count(),
        'Examiners': Examiner.query.count(),
        'Students': Student.query.count(),
        'Slots': Slot.query.count(),
        'Bookings': Booking.query.count(),
    }
    pending = Examiner.query.filter_by(status='Pending').count()
    return render_template('admin/dashboard.html', counts=counts, pending=pending)


# --- 2. Courses ---
@bp.route('/courses', methods=['GET', 'POST'])
@role_required('Admin')
def manage_courses():
    if request.method == 'POST':
        code = request.form['code'].strip()
        name = request.form['name'].strip()
        if not code or not name:
            flash('Course code and name are required.', 'danger')
        elif Course.query.filter_by(code=code).first():
            flash('That course code already exists.', 'danger')
        else:
            db.session.add(Course(code=code, name=name, description=request.form['description']))
            db.session.commit()
            flash('Course added.', 'success')
        return redirect(url_for('admin_routes.manage_courses'))
    return render_template('admin/manage_courses.html', courses=Course.query.all())


@bp.route('/courses/edit/<int:course_id>', methods=['POST'])
@role_required('Admin')
def edit_course(course_id):
    course = db.get_or_404(Course, course_id)
    course.name = request.form['name'].strip() or course.name
    course.description = request.form['description']
    course.status = request.form['status']
    db.session.commit()
    flash('Course updated.', 'success')
    return redirect(url_for('admin_routes.manage_courses'))


@bp.route('/courses/delete/<int:course_id>', methods=['POST'])
@role_required('Admin')
def delete_course(course_id):
    course = db.get_or_404(Course, course_id)
    if course.exams:
        flash('This course has examinations. Set it to Inactive instead of deleting.', 'danger')
    else:
        db.session.delete(course)
        db.session.commit()
        flash('Course deleted.', 'info')
    return redirect(url_for('admin_routes.manage_courses'))


# --- 3. Examinations ---
@bp.route('/exams')
@role_required('Admin')
def manage_exams():
    return render_template('admin/manage_exams.html', exams=Exam.query.all(), statuses=EXAM_STATUSES)


@bp.route('/exams/add', methods=['GET', 'POST'])
@bp.route('/exams/edit/<int:exam_id>', methods=['GET', 'POST'])
@role_required('Admin')
def add_edit_exam(exam_id=None):
    exam = db.get_or_404(Exam, exam_id) if exam_id else None
    if request.method == 'POST':
        f = request.form
        # Step 1: check the numbers and dates
        try:
            duration = int(f['duration'])
            max_marks = int(f['max_marks'])
            if duration <= 0 or max_marks <= 0:
                raise ValueError
        except ValueError:
            flash('Duration and maximum marks must be positive numbers.', 'danger')
            return redirect(request.url)
        if (f['slot_start'] and f['slot_end'] and f['slot_start'] > f['slot_end']) or \
           (f['book_start'] and f['book_end'] and f['book_start'] > f['book_end']):
            flash('A start date cannot be after its end date.', 'danger')
            return redirect(request.url)
        # Step 2: save
        if exam is None:
            exam = Exam()
            db.session.add(exam)
        exam.name = f['name'].strip()
        exam.course_id = int(f['course_id'])
        exam.exam_type = f['exam_type']
        exam.duration, exam.max_marks = duration, max_marks
        exam.slot_start, exam.slot_end = f['slot_start'] or None, f['slot_end'] or None
        exam.book_start, exam.book_end = f['book_start'] or None, f['book_end'] or None
        exam.examiner_id = int(f['examiner_id']) if f['examiner_id'] else None
        exam.status = f['status']
        db.session.commit()
        flash('Examination saved.', 'success')
        return redirect(url_for('admin_routes.manage_exams'))
    return render_template('admin/add_edit_exam.html', exam=exam, courses=Course.query.all(),
                           examiners=Examiner.query.filter_by(status='Approved').all(),
                           types=EXAM_TYPES, statuses=EXAM_STATUSES)


# Open / close slot creation and booking = change the exam status
@bp.route('/exams/status/<int:exam_id>', methods=['POST'])
@role_required('Admin')
def set_exam_status(exam_id):
    exam = db.get_or_404(Exam, exam_id)
    exam.status = request.form['status']
    db.session.commit()
    flash('Status changed to ' + exam.status + '.', 'success')
    return redirect(url_for('admin_routes.manage_exams'))


@bp.route('/exams/delete/<int:exam_id>', methods=['POST'])
@role_required('Admin')
def delete_exam(exam_id):
    exam = db.get_or_404(Exam, exam_id)
    if exam.slots:
        flash('This examination already has slots. Set its status to Closed instead.', 'danger')
    else:
        Rubric.query.filter_by(exam_id=exam.id).delete()
        db.session.delete(exam)
        db.session.commit()
        flash('Examination deleted.', 'info')
    return redirect(url_for('admin_routes.manage_exams'))


# --- 4. Rubrics ---
@bp.route('/exams/<int:exam_id>/rubrics', methods=['GET', 'POST'])
@role_required('Admin')
def manage_rubrics(exam_id):
    exam = db.get_or_404(Exam, exam_id)
    if request.method == 'POST':
        try:
            max_marks = int(request.form['max_marks'])
            weightage = int(request.form['weightage'] or 0)
            if max_marks <= 0:
                raise ValueError
        except ValueError:
            flash('Marks and weightage must be valid numbers.', 'danger')
            return redirect(request.url)
        db.session.add(Rubric(exam_id=exam.id, criterion=request.form['criterion'].strip(),
                              max_marks=max_marks, weightage=weightage,
                              description=request.form['description']))
        db.session.commit()
        flash('Criterion added.', 'success')
        return redirect(request.url)
    return render_template('admin/manage_rubrics.html', exam=exam)


@bp.route('/rubrics/edit/<int:rubric_id>', methods=['POST'])
@role_required('Admin')
def edit_rubric(rubric_id):
    rubric = db.get_or_404(Rubric, rubric_id)
    try:
        max_marks = int(request.form['max_marks'])
        weightage = int(request.form['weightage'] or 0)
        if max_marks <= 0:
            raise ValueError
    except ValueError:
        flash('Marks and weightage must be valid numbers.', 'danger')
        return redirect(url_for('admin_routes.manage_rubrics', exam_id=rubric.exam_id))
    rubric.criterion = request.form['criterion'].strip() or rubric.criterion
    rubric.max_marks, rubric.weightage = max_marks, weightage
    rubric.description = request.form['description']
    db.session.commit()
    flash('Criterion updated.', 'success')
    return redirect(url_for('admin_routes.manage_rubrics', exam_id=rubric.exam_id))


@bp.route('/rubrics/delete/<int:rubric_id>', methods=['POST'])
@role_required('Admin')
def delete_rubric(rubric_id):
    rubric = db.get_or_404(Rubric, rubric_id)
    exam_id = rubric.exam_id
    if Mark.query.filter_by(rubric_id=rubric.id).first():
        flash('This criterion is already used in evaluations.', 'danger')
    else:
        db.session.delete(rubric)
        db.session.commit()
        flash('Criterion deleted.', 'info')
    return redirect(url_for('admin_routes.manage_rubrics', exam_id=exam_id))


# --- 5. Examiners (approve / deactivate) ---
@bp.route('/examiners')
@role_required('Admin')
def manage_examiners():
    return render_template('admin/manage_examiners.html', examiners=Examiner.query.all())


@bp.route('/examiners/add', methods=['POST'])
@role_required('Admin')
def add_examiner():
    f = request.form
    username = f['username'].strip()
    if not username or not f['name'].strip() or len(f['password']) < 6:
        flash('Fill all fields. Password needs at least 6 characters.', 'danger')
    elif User.query.filter_by(username=username).first():
        flash('That username is already taken.', 'danger')
    else:
        user = User(username=username, role='Examiner')
        user.set_password(f['password'])
        db.session.add(user)
        db.session.commit()
        db.session.add(Examiner(user_id=user.id, name=f['name'].strip(), department=f['department'],
                                contact=f['contact'], status='Approved'))   # added by admin = already approved
        db.session.commit()
        flash('Examiner added and approved.', 'success')
    return redirect(url_for('admin_routes.manage_examiners'))


@bp.route('/examiners/<int:examiner_id>/<action>', methods=['POST'])
@role_required('Admin')
def examiner_action(examiner_id, action):
    examiner = db.get_or_404(Examiner, examiner_id)
    if action == 'approve':
        examiner.status = 'Approved'
    elif action == 'deactivate':
        examiner.status = 'Deactivated'
    db.session.commit()
    flash('Examiner is now ' + examiner.status + '.', 'success')
    return redirect(url_for('admin_routes.manage_examiners'))


# --- 6. Students ---
@bp.route('/students')
@role_required('Admin')
def manage_students():
    return render_template('admin/manage_students.html', students=Student.query.all())


# --- 7. All slots + change examiner ---
@bp.route('/slots')
@role_required('Admin')
def view_slots():
    return render_template('admin/view_slots.html', slots=Slot.query.order_by(Slot.date).all(),
                           examiners=Examiner.query.filter_by(status='Approved').all())


@bp.route('/slots/change_examiner/<int:slot_id>', methods=['POST'])
@role_required('Admin')
def change_examiner(slot_id):
    slot = db.get_or_404(Slot, slot_id)
    slot.examiner_id = int(request.form['examiner_id'])
    db.session.commit()
    flash('Examiner changed for this slot.', 'success')
    return redirect(url_for('admin_routes.view_slots'))


# --- 8. All bookings + reschedule ---
@bp.route('/bookings')
@role_required('Admin')
def view_bookings():
    return render_template('admin/view_bookings.html',
                           bookings=Booking.query.order_by(Booking.id.desc()).all())


@bp.route('/bookings/reschedule/<int:booking_id>', methods=['POST'])
@role_required('Admin')
def reschedule_booking(booking_id):
    booking = db.get_or_404(Booking, booking_id)
    new_slot = db.get_or_404(Slot, int(request.form['slot_id']))
    if booking.status != 'Booked' or new_slot.exam_id != booking.slot.exam_id:
        flash('Cannot move this booking.', 'danger')
    elif new_slot.seats_left() <= 0:
        flash('That slot is full.', 'danger')
    else:
        old_slot = booking.slot
        booking.slot_id = new_slot.id
        db.session.commit()
        old_slot.update_status()
        new_slot.update_status()
        db.session.commit()
        flash('Booking moved.', 'success')
    return redirect(url_for('admin_routes.view_bookings'))


# --- 9. Search by name or ID ---
@bp.route('/search')
@role_required('Admin')
def search():
    q = request.args.get('q', '').strip()
    students, examiners, exams, bookings = [], [], [], []
    if q:
        like = '%' + q + '%'
        def id_is(column):
            return (column == int(q)) if q.isdigit() else false()
        students = Student.query.filter(or_(Student.name.ilike(like), id_is(Student.id))).all()
        examiners = Examiner.query.filter(or_(Examiner.name.ilike(like), id_is(Examiner.id))).all()
        exams = Exam.query.filter(or_(Exam.name.ilike(like), id_is(Exam.id))).all()
        bookings = Booking.query.join(Student).filter(or_(Student.name.ilike(like), id_is(Booking.id))).all()
    return render_template('admin/search.html', q=q, students=students, examiners=examiners,
                           exams=exams, bookings=bookings)
