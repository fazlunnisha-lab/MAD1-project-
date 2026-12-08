# examiner_routes.py - everything the Examiner can do
from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from emp_app.models import Exam, Slot, Booking, Mark
from emp_app.extensions import db, role_required

bp = Blueprint('examiner_routes', __name__, url_prefix='/examiner')


# --- Helper functions ---
def get_examiner_profile():
    """The Examiner row of the logged-in user."""
    return current_user.examiner_profile


def my_slot_or_none(slot_id):
    """Return the slot only if it belongs to this examiner."""
    slot = db.session.get(Slot, slot_id)
    if slot is None or slot.examiner_id != get_examiner_profile().id:
        return None
    return slot


def check_slot_form(form):
    """Check the slot form. Returns an error message or None."""
    try:
        capacity = int(form['capacity'])
    except ValueError:
        return 'Capacity must be a number.'
    if capacity <= 0:
        return 'Capacity must be at least 1.'
    if not form['date'] or form['date'] < date.today().isoformat():
        return 'Choose today or a future date.'
    if form['start_time'] >= form['end_time']:
        return 'End time must be after start time.'
    return None


# --- 1. Dashboard ---
@bp.route('/dashboard')
@role_required('Examiner')
def examiner_dashboard():
    examiner = get_examiner_profile()
    exams = Exam.query.filter_by(examiner_id=examiner.id).all()
    slots = Slot.query.filter_by(examiner_id=examiner.id).order_by(Slot.date).all()
    booked_students = sum(s.booked_count() for s in slots)
    pending = Booking.query.join(Slot).filter(Slot.examiner_id == examiner.id,
                                              Booking.status == 'Booked').count()
    return render_template('examiner/dashboard.html', exams=exams, slots=slots,
                           booked_students=booked_students, pending=pending)


# --- 2. Create slots (only during the slot creation period) ---
@bp.route('/slots', methods=['GET', 'POST'])
@role_required('Examiner')
def manage_slots():
    examiner = get_examiner_profile()
    my_exams = Exam.query.filter_by(examiner_id=examiner.id).all()
    if request.method == 'POST':
        exam = db.session.get(Exam, int(request.form['exam_id']))
        error = check_slot_form(request.form)
        if exam is None or exam.examiner_id != examiner.id:
            flash('That examination is not assigned to you.', 'danger')
        elif not exam.slot_creation_open():
            flash('Slot creation is closed for this examination.', 'danger')
        elif error:
            flash(error, 'danger')
        else:
            db.session.add(Slot(exam_id=exam.id, examiner_id=examiner.id, date=request.form['date'],
                                start_time=request.form['start_time'], end_time=request.form['end_time'],
                                capacity=int(request.form['capacity'])))
            db.session.commit()
            flash('Slot created.', 'success')
        return redirect(url_for('examiner_routes.manage_slots'))
    slots = Slot.query.filter_by(examiner_id=examiner.id).order_by(Slot.date).all()
    return render_template('examiner/manage_slots.html', exams=my_exams, slots=slots)


# --- 3. Edit / delete a slot (only before booking starts) ---
@bp.route('/slots/edit/<int:slot_id>', methods=['GET', 'POST'])
@role_required('Examiner')
def edit_slot(slot_id):
    slot = my_slot_or_none(slot_id)
    if slot is None:
        flash('Slot not found.', 'danger')
        return redirect(url_for('examiner_routes.manage_slots'))
    if not slot.exam.slot_creation_open():
        flash('This slot can no longer be changed (booking has started).', 'danger')
        return redirect(url_for('examiner_routes.manage_slots'))
    if request.method == 'POST':
        error = check_slot_form(request.form)
        if error:
            flash(error, 'danger')
            return redirect(request.url)
        if int(request.form['capacity']) < slot.booked_count():
            flash('Capacity cannot be less than students already booked.', 'danger')
            return redirect(request.url)
        slot.date = request.form['date']
        slot.start_time = request.form['start_time']
        slot.end_time = request.form['end_time']
        slot.capacity = int(request.form['capacity'])
        slot.update_status()
        db.session.commit()
        flash('Slot updated.', 'success')
        return redirect(url_for('examiner_routes.manage_slots'))
    return render_template('examiner/edit_slot.html', slot=slot)


@bp.route('/slots/delete/<int:slot_id>', methods=['POST'])
@role_required('Examiner')
def delete_slot(slot_id):
    slot = my_slot_or_none(slot_id)
    if slot is None:
        flash('Slot not found.', 'danger')
    elif not slot.exam.slot_creation_open() or slot.bookings:
        flash('Cannot delete: booking started or students are booked.', 'danger')
    else:
        db.session.delete(slot)
        db.session.commit()
        flash('Slot deleted.', 'info')
    return redirect(url_for('examiner_routes.manage_slots'))


# --- 4. Students booked in a slot ---
@bp.route('/slots/<int:slot_id>/students')
@role_required('Examiner')
def slot_students(slot_id):
    slot = my_slot_or_none(slot_id)
    if slot is None:
        flash('Slot not found.', 'danger')
        return redirect(url_for('examiner_routes.manage_slots'))
    bookings = [b for b in slot.bookings if b.status != 'Cancelled']
    return render_template('examiner/slot_students.html', slot=slot, bookings=bookings)


# --- 5. Evaluate a student with the rubric ---
@bp.route('/evaluate/<int:booking_id>', methods=['GET', 'POST'])
@role_required('Examiner')
def evaluate(booking_id):
    booking = db.get_or_404(Booking, booking_id)
    # only the examiner of this slot may evaluate
    if booking.slot.examiner_id != get_examiner_profile().id or booking.status == 'Cancelled':
        flash('You cannot evaluate this student.', 'danger')
        return redirect(url_for('examiner_routes.examiner_dashboard'))
    rubrics = booking.slot.exam.rubrics
    if request.method == 'POST':
        # Step 1: read and check the marks for every criterion
        new_marks = {}
        try:
            for r in rubrics:
                value = int(request.form['marks_' + str(r.id)])
                if value < 0 or value > r.max_marks:
                    raise ValueError
                new_marks[r.id] = value
        except (ValueError, KeyError):
            flash('Marks must be whole numbers from 0 up to the maximum of each criterion.', 'danger')
            return redirect(request.url)
        # Step 2: replace old marks, save total and remarks
        Mark.query.filter_by(booking_id=booking.id).delete()
        for rubric_id, value in new_marks.items():
            db.session.add(Mark(booking_id=booking.id, rubric_id=rubric_id, marks=value))
        booking.total = sum(new_marks.values())
        booking.remarks = request.form['remarks']
        booking.status = 'Completed'
        db.session.commit()
        flash('Marks submitted.', 'success')
        return redirect(url_for('examiner_routes.slot_students', slot_id=booking.slot_id))
    return render_template('examiner/evaluate.html', booking=booking, rubrics=rubrics)
