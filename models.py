# models.py - all database tables
from datetime import date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from emp_app.extensions import db, login_manager


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(200))
    role = db.Column(db.String(20))          

    examiner_profile = db.relationship('Examiner', backref='user', uselist=False)
    student_profile = db.relationship('Student', backref='user', uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300))
    status = db.Column(db.String(20), default='Active')       
    exams = db.relationship('Exam', backref='course')


class Examiner(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    name = db.Column(db.String(100))
    department = db.Column(db.String(100))
    contact = db.Column(db.String(50))
    status = db.Column(db.String(20), default='Pending')     
    exams = db.relationship('Exam', backref='examiner')
    slots = db.relationship('Slot', backref='examiner')


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    name = db.Column(db.String(100))
    contact = db.Column(db.String(50))
    bookings = db.relationship('Booking', backref='student')


class Exam(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey('examiner.id'))   
    name = db.Column(db.String(100), nullable=False)
    exam_type = db.Column(db.String(30))      
    duration = db.Column(db.Integer)          
    max_marks = db.Column(db.Integer)
    # dates are saved as text 'YYYY-MM-DD' so they are easy to compare
    slot_start = db.Column(db.String(10))
    slot_end = db.Column(db.String(10))
    book_start = db.Column(db.String(10))
    book_end = db.Column(db.String(10))
    # Draft / Slot Creation / Booking Open / Closed / Completed
    status = db.Column(db.String(20), default='Draft')
    rubrics = db.relationship('Rubric', backref='exam')
    slots = db.relationship('Slot', backref='exam')

    def slot_creation_open(self):
        today = date.today().isoformat()
        return (self.status == 'Slot Creation'
                and (not self.slot_start or today >= self.slot_start)
                and (not self.slot_end or today <= self.slot_end))

    def booking_open(self):
        today = date.today().isoformat()
        return (self.status == 'Booking Open'
                and (not self.book_start or today >= self.book_start)
                and (not self.book_end or today <= self.book_end))


class Rubric(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exam.id'), nullable=False)
    criterion = db.Column(db.String(100), nullable=False)
    max_marks = db.Column(db.Integer, nullable=False)
    weightage = db.Column(db.Integer)
    description = db.Column(db.String(200))


class Slot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exam.id'), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey('examiner.id'), nullable=False)
    date = db.Column(db.String(10))           
    start_time = db.Column(db.String(5))    
    end_time = db.Column(db.String(5))
    capacity = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='Available')   
    bookings = db.relationship('Booking', backref='slot')

    def booked_count(self):
        return len([b for b in self.bookings if b.status != 'Cancelled'])

    def seats_left(self):
        return self.capacity - self.booked_count()

    def update_status(self):
        """Call after every booking / cancel so Full is set automatically."""
        self.status = 'Full' if self.seats_left() <= 0 else 'Available'


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey('slot.id'), nullable=False)
    booking_date = db.Column(db.String(10), default=lambda: date.today().isoformat())
    status = db.Column(db.String(20), default='Booked')       
    total = db.Column(db.Integer)
    remarks = db.Column(db.Text)
    marks = db.relationship('Mark', backref='booking')


class Mark(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False)
    rubric_id = db.Column(db.Integer, db.ForeignKey('rubric.id'), nullable=False)
    marks = db.Column(db.Integer, nullable=False)
    rubric = db.relationship('Rubric')
