class Config:
    SQLALCHEMY_DATABASE_URI = 'mysql+mysqlconnector://root:MYPROJECT@localhost/attendance_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = 'MYATTENDANCEPROJECT'  