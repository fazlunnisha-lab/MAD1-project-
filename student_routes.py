# student_routes.py - everything the Student can do
from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from emp_app.models import Course, Exam, Slot, Booking
from emp_app.extensions import db, role_required

bp = Blueprint('student_routes', __name__, url_prefix='/student')


# --- Helper function ---
def get_student_profile():
    """The Student row of the logged-in user."""
    return current_user.student_profile


# --- 1. Dashboard ---
@bp.route('/dashboard')
@role_required('Student')
def student_dashboard():
    student = get_student_profile()
    today = date.today().isoformat()
    my_bookings = Booking.query.filter_by(student_id=student.id).all()
    booked = [b for b in my_bookings if b.status == 'Booked']
    upcoming = [b for b in booked if b.slot.date >= today]
    results = [b for b in my_bookings if b.status == 'Completed']
    open_exams = [e for e in Exam.query.all() if e.booking_open()]
    open_slots = [s for e in open_exams for s in e.slots if s.seats_left() > 0]
    return render_template('student/dashboard.html', open_exams=open_exams, open_slots=open_slots,
                           upcoming=upcoming, booked=booked, results=results)


# --- 2. Booking in 3 steps ---
# Step 1: search / filter the examinations
@bp.route('/exams')
@role_required('Student')
def browse_exams():
    q = request.args.get('q', '').strip()
    course_id = request.args.get('course_id', type=int)
    query = Exam.query.filter(Exam.status != 'Draft')
    if q:
        query = query.filter(Exam.name.ilike('%' + q + '%'))
    if course_id:
        query = query.filter(Exam.course_id == course_id)
    return render_template('student/browse_exams.html', exams=query.all(), q=q,
                           course_id=course_id, courses=Course.query.all())


# Step 2: see the slots of one examination
@bp.route('/exams/<int:exam_id>/slots')
@role_required('Student')
def select_slot(exam_id):
    exam = db.get_or_404(Exam, exam_id)
    return render_template('student/select_slot.html', exam=exam)


# Step 3: confirm the booking
@bp.route('/book/<int:slot_id>', methods=['POST'])
@role_required('Student')
def confirm_booking(slot_id):
    slot = db.get_or_404(Slot, slot_id)
    student = get_student_profile()

    if not slot.exam.booking_open():
        flash('Booking is not open for this examination.', 'danger')
        return redirect(url_for('student_routes.browse_exams'))
    if slot.seats_left() <= 0:
        flash('This slot is full.', 'danger')
        return redirect(url_for('student_routes.select_slot', exam_id=slot.exam_id))
    # one booking per examination
    already = Booking.query.join(Slot).filter(Booking.student_id == student.id,
                                              Slot.exam_id == slot.exam_id,
                                              Booking.status != 'Cancelled').first()
    if already:
        flash('You already have a booking for this examination.', 'warning')
        return redirect(url_for('student_routes.booking_history'))

    db.session.add(Booking(student_id=student.id, slot_id=slot.id))
    db.session.commit()
    slot.update_status()          # becomes Full automatically when capacity is reached
    db.session.commit()
    flash('Slot booked on ' + slot.date + ' at ' + slot.start_time + '.', 'success')
    return redirect(url_for('student_routes.booking_history'))


# --- 3. History and cancellation ---
@bp.route('/bookings')
@role_required('Student')
def booking_history():
    bookings = Booking.query.filter_by(student_id=get_student_profile().id).order_by(Booking.id.desc()).all()
    return render_template('student/booking_history.html', bookings=bookings)


@bp.route('/bookings/cancel/<int:booking_id>', methods=['POST'])
@role_required('Student')
def cancel_booking(booking_id):
    booking = db.get_or_404(Booking, booking_id)
    if booking.student_id != get_student_profile().id:
        flash('Unauthorized action.', 'danger')
    elif booking.status != 'Booked':
        flash('Only active bookings can be cancelled.', 'danger')
    elif not booking.slot.exam.booking_open():
        flash('The booking deadline has passed.', 'danger')
    else:
        booking.status = 'Cancelled'
        db.session.commit()
        booking.slot.update_status()
        db.session.commit()
        flash('Booking cancelled.', 'info')
    return redirect(url_for('student_routes.booking_history'))


# --- 4. Results and feedback ---
@bp.route('/results')
@role_required('Student')
def view_results():
    results = Booking.query.filter_by(student_id=get_student_profile().id, status='Completed').all()
    return render_template('student/view_results.html', results=results)


# --- 5. Edit profile ---
@bp.route('/profile', methods=['GET', 'POST'])
@role_required('Student')
def edit_profile():
    student = get_student_profile()
    if request.method == 'POST':
        student.name = request.form['name'].strip() or student.name
        student.contact = request.form['contact']
        if request.form['password']:
            if len(request.form['password']) < 6:
                flash('New password needs at least 6 characters.', 'danger')
                return redirect(url_for('student_routes.edit_profile'))
            current_user.set_password(request.form['password'])
        db.session.commit()
        flash('Profile updated.', 'success')
        return redirect(url_for('student_routes.edit_profile'))
    return render_template('student/edit_profile.html', student=student)
