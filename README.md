# MAD1-project-
Examination Management Portal (EMP): a Flask web app for managing exam slots, bookings and rubric-based evaluation for Admin, Examiner and Student roles. IITM BS MAD-1 project.
A role-based web application built with Flask for managing examinations, examiner slots, student bookings and rubric-based evaluation. Developed as the Modern Application Development I (MAD-1) project for the IIT Madras BS Degree program.

Name: Fazlun Nisha
Roll No: 24f1000564

Features

Admin

Dashboard with totals for courses, examinations, examiners, students, slots and bookings
Create, edit and delete courses and examinations
Create and manage examination rubrics
Add, approve or deactivate examiners
Configure examination timelines, and open or close slot creation and student booking
View all slots and bookings, reschedule bookings and change the assigned examiner
Search students, examiners, examinations and bookings by name or ID

Examiner

Register and log in (needs admin approval)
View assigned examinations
Create, update and remove slots during the slot creation period
View booked students, evaluate them with rubrics, and submit marks and remarks

Student

Register and log in
Search and filter examinations
Book a slot in 3 steps (choose exam, choose slot, confirm) and cancel before the booking deadline
View booking history, upcoming examinations, results and feedback
Edit profile

Rules enforced

No overbooking, and a slot becomes Full automatically when capacity is reached
No duplicate booking for the same examination
Examiners can evaluate only students booked in their own slots
Slot creation and booking are allowed only in their own periods
Tech Stack
Backend: Flask, Flask-SQLAlchemy, Flask-Login
Frontend: Jinja2, HTML, CSS, Bootstrap 5 (no JavaScript for core features)
Database: SQLite (created programmatically)
Project Structure
emp_exam/
├── run.py                   # starts the app
├── requirement.txt
└── emp_app/
    ├── __init__.py          # create_app(): db, login, blueprints, error pages
    ├── config.py
    ├── extensions.py        # db, login manager, role_required
    ├── models.py            # database tables
    ├── routes.py            # home, register, login, logout
    ├── admin_routes.py
    ├── examiner_routes.py
    ├── student_routes.py
    ├── static/style.css
    └── templates/           # layout.html + admin/ examiner/ student/ pages
Database Tables

User, Course, Examiner, Student, Exam, Rubric, Slot, Booking, Mark

How to Run
pip install -r requirement.txt
python run.py

Open http://127.0.0.1:5000

Default admin login: admin / admin123 (created automatically with the database).

Quick Test Order
Register an Examiner, then log in as admin and approve them.
Admin: add a course, add an exam (assign the examiner), add rubric criteria.
Admin: set the exam status to Slot Creation, then the examiner creates a slot.
Admin: set the status to Booking Open, then a registered student books the slot.
Examiner: open the slot, evaluate the student. Student: view the result.
