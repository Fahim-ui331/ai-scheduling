import random
from sqlalchemy.orm import Session
from database import init_db, SessionLocal
from data_models import Student

# ---------------------------------------------------------
# Configuration for UIU-Style Test Data
# ---------------------------------------------------------

# Maps Department Codes to Names
DEPT_MAP = {
    "01": "CSE (Computer Science & Engineering)",
    "21": "BBA (Bachelor of Business Administration)",
    "11": "EEE (Electrical and Electronic Engineering)"
}

NAMES = [
    "Aminul Islam", "Tasnima Rahman", "Fahim Ahmed", "Nazmul Hasan",
    "Rafiul Karim", "Sadia Jahan", "Nafisa Chowdhury", "Tanzim Hossain",
    "Mehedi Rahman", "Tasnim Noor", "Shahriar Kabir", "Anika Rahman",
    "Tanvir Alam", "Raisul Hasan", "Farhana Akter", "Sajid Mahmud"
]

def generate_students(num_students=30):
    """Generate realistic student data for UIU testing."""
    students = []
    for i in range(1, num_students + 1):
        # Select a department code
        d_code = random.choice(list(DEPT_MAP.keys()))
        
        # Generate UIU style ID: e.g., 011212001
        student_id = f"{d_code}1212{i:03d}" 
        name = random.choice(NAMES)
        cgpa = round(random.uniform(2.5, 4.0), 2)
        
        # 90% chance they are eligible
        payment_cleared = random.random() > 0.1  
        evaluation_done = random.random() > 0.1  
        
        level = random.choice([1, 2, 3, 4])

        # Logic for Prerequisites:
        # We give some students credit for CSE 1111 so they can test CSE 1115
        completed = ""
        if d_code == "01":
             # Randomly decide if they've finished the prerequisite
            completed = "CSE 1111,BDS 1201" if random.random() > 0.3 else "BDS 1201"

        st = Student(
            student_id=student_id,
            name=name,
            password="123", # Default simple password
            cgpa=cgpa,
            payment_cleared=payment_cleared,
            evaluation_done=evaluation_done,
            level=level,
            department=DEPT_MAP[d_code],
            completed_courses=completed
        )
        students.append(st)
    return students

def seed_students():
    """Insert generated students into database."""
    print("🌱 Seeding Students into Database...")
    init_db() 
    sess: Session = SessionLocal()
    try:
        # We generate 20 students for a good sample size
        students = generate_students(20)
        
        for st in students:
            # merge() will update the student if the ID already exists
            sess.merge(st)  
            
        sess.commit()
        print(f"✅ Successfully inserted {len(students)} students.")
        print(f"👉 Login Example: ID: {students[0].student_id} | Password: 123")
    except Exception as e:
        sess.rollback()
        print(f"❌ Error seeding students: {e}")
    finally:
        sess.close()

if __name__ == "__main__":
    seed_students()