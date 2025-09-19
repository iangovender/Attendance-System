import os

class Config:
    SQLALCHEMY_DATABASE_URI = 'mysql+mysqlconnector://root:MYPROJECT@localhost/attendance_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = 'MYATTENDANCEPROJECT'  

    # Facial data upload settings
    UPLOAD_FOLDER = 'facial_data'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}