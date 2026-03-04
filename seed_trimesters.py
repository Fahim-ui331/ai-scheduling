from database import SessionLocal
from data_models import Student

sess = SessionLocal()

# 1. The Freshman (Default Courses, 0.0 GPA)
freshman = Student(
    student_id='FR_2024',
    name='Freshman Student',
    cgpa=0.0,
    level=1, # 1st Trimester
    department='CSE',
    payment_cleared=True,
    evaluation_done=True
)

# 2. The Senior (Choosing own courses, 3.8 GPA)
senior = Student(
    student_id='SR_2024',
    name='Senior Student',
    cgpa=3.8,
    level=4, # 4th Trimester+
    department='CSE',
    payment_cleared=True,
    evaluation_done=True
)

sess.add(freshman)
sess.add(senior)
sess.commit()
print("✅ Database updated with Freshman (0.0) and Senior (3.8) logic.")