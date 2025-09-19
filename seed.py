from app import app, db
from app.models import User, Role, Module, Assignment, Enrollment, ClassSession, ClassType, Attendance, AttendanceStatus, FacialData
from werkzeug.security import generate_password_hash
from datetime import date, time

def seed_database():
    with app.app_context():
        try:
            # Create Admin
            admin = User.query.filter_by(email='admin@example.com').first()
            if not admin:
                admin = User(
                    full_name='Admin User',
                    email='admin@example.com',
                    password_hash=generate_password_hash('adminpass'),
                    role=Role.admin
                )
                db.session.add(admin)
                print("Admin created.")

            # Create Lecturer
            lecturer = User.query.filter_by(email='lecturer@example.com').first()
            if not lecturer:
                lecturer = User(
                    full_name='Dr. John Lecturer',
                    email='lecturer@example.com',
                    password_hash=generate_password_hash('lectpass'),
                    role=Role.lecturer
                )
                db.session.add(lecturer)
                print("Lecturer created.")

            # Create Students
            students = []
            for i in range(1, 4):
                student_number = f'S00{i}'
                email = f'student{i}@example.com'
                student = User.query.filter_by(student_number=student_number).first()
                if not student:
                    student = User(
                        full_name=f'Student {i}',
                        email=email,
                        student_number=student_number,
                        password_hash=generate_password_hash('studpass'),
                        role=Role.student
                    )
                    db.session.add(student)
                    print(f"Student {i} created.")
                students.append(student)

            # Commit users
            db.session.commit()

            # Create Module
            module = Module.query.filter_by(module_code='CS101').first()
            if not module:
                module = Module(
                    module_code='CS101',
                    module_name='Introduction to Computer Science',
                    description='Basic CS course'
                )
                db.session.add(module)
                db.session.commit()
                print("Module created.")

            # Assign lecturer to module
            assignment = Assignment.query.filter_by(lecturer_id=lecturer.user_id, module_id=module.module_id).first()
            if not assignment:
                assignment = Assignment(
                    lecturer_id=lecturer.user_id,
                    module_id=module.module_id,
                    assigned_date=date(2025, 9, 1)
                )
                db.session.add(assignment)
                db.session.commit()
                print("Assignment created.")

            # Enroll students in module
            for student in students:
                enrollment = Enrollment.query.filter_by(student_id=student.user_id, module_id=module.module_id).first()
                if not enrollment:
                    enrollment = Enrollment(
                        student_id=student.user_id,
                        module_id=module.module_id,
                        enrollment_date=date(2025, 9, 1)
                    )
                    db.session.add(enrollment)
                    print(f"Student {student.student_number} enrolled.")
            db.session.commit()

            # Create ClassSessions over September 2025 at different days/times
            classes = [
                {'date': date(2025, 9, 2), 'start': time(9, 0), 'end': time(10, 0)},  # Tuesday
                {'date': date(2025, 9, 5), 'start': time(10, 0), 'end': time(11, 0)},  # Friday
                {'date': date(2025, 9, 10), 'start': time(9, 0), 'end': time(10, 0)},  # Wednesday
                {'date': date(2025, 9, 15), 'start': time(14, 0), 'end': time(15, 0)},  # Monday
                {'date': date(2025, 9, 20), 'start': time(11, 0), 'end': time(12, 0)},  # Saturday
                {'date': date(2025, 9, 25), 'start': time(15, 0), 'end': time(16, 0)}   # Thursday
            ]

            class_sessions = []
            for cls in classes:
                session = ClassSession.query.filter_by(module_id=module.module_id, class_date=cls['date']).first()
                if not session:
                    session = ClassSession(
                        module_id=module.module_id,
                        lecturer_id=lecturer.user_id,
                        class_type=ClassType.lecture,
                        class_date=cls['date'],
                        start_time=cls['start'],
                        end_time=cls['end'],
                        location='Room 101'
                    )
                    db.session.add(session)
                    print(f"Class on {cls['date']} created.")
                class_sessions.append(session)
            db.session.commit()

            # Create Attendance records (default absent, then set some present for variety)
            for session in class_sessions:
                for student in students:
                    att = Attendance.query.filter_by(student_id=student.user_id, class_id=session.class_id).first()
                    if not att:
                        att = Attendance(
                            student_id=student.user_id,
                            class_id=session.class_id,
                            attendance_status=AttendanceStatus.absent
                        )
                        db.session.add(att)
            
            # Set some to present (e.g., Student1 present all, Student2 missed some, Student3 missed more)
            Attendance.query.filter_by(student_id=students[0].user_id).update({'attendance_status': AttendanceStatus.present})
            Attendance.query.filter_by(student_id=students[1].user_id, class_id=class_sessions[0].class_id).update({'attendance_status': AttendanceStatus.present})
            Attendance.query.filter_by(student_id=students[1].user_id, class_id=class_sessions[1].class_id).update({'attendance_status': AttendanceStatus.present})
            Attendance.query.filter_by(student_id=students[1].user_id, class_id=class_sessions[2].class_id).update({'attendance_status': AttendanceStatus.present})
            Attendance.query.filter_by(student_id=students[1].user_id, class_id=class_sessions[3].class_id).update({'attendance_status': AttendanceStatus.present})
            # Student2 absent for last 2
            Attendance.query.filter_by(student_id=students[2].user_id, class_id=class_sessions[0].class_id).update({'attendance_status': AttendanceStatus.present})
            Attendance.query.filter_by(student_id=students[2].user_id, class_id=class_sessions[1].class_id).update({'attendance_status': AttendanceStatus.present})
            # Student3 absent for others

            db.session.commit()
            print("Attendance records created.")

            # Optional: Add placeholder facial data for students (since no real images)
            for student in students:
                facial = FacialData.query.filter_by(student_id=student.user_id).first()
                if not facial:
                    facial = FacialData(
                        student_id=student.user_id,
                        image_path=f'student_{student.student_number}.jpg'  # Assume files exist or placeholders
                    )
                    db.session.add(facial)
                    print(f"Facial data for {student.student_number} added.")
            db.session.commit()

            print("Database seeded successfully!")
        except Exception as e:
            db.session.rollback()
            print(f"Error during seeding: {str(e)}")

if __name__ == '__main__':
    seed_database()