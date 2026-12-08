# config.py - basic settings
class Config:
    SECRET_KEY = 'exam_admin_portal'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///emp.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
