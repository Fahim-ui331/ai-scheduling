from database import engine, SessionLocal, init_db
from data_models import Base, Student, Preference, Section
import os

def reset_and_seed():
    # 1. Delete the old database file to start fresh
    if os.path.exists("ai_schedule.db"):
        os.remove("ai_schedule.db")
        print("🗑️ Old database deleted.")

    # 2. Create tables
    init_db()
    print("🏗️ Database tables recreated.")

    sess = SessionLocal()
    try:
        # 3. Create a Test Student (ID: S001)
        # We set flags to True (1) so the AI doesn't block them
        test_stu = Student(
            student_id="S001",
            name="Test User",
            password="123",
            cgpa=3.8,
            payment_cleared=True,
            evaluation_done=True
        )
        sess.add(test_stu)
        sess.commit() # Save student to get their primary key ID
        print(f"👤 Student S001 created with ID: {test_stu.id}")

        # 4. Add a manual preference
        # We assume section IDs 1, 2, and 3 will exist after you run your ingest script
        pref = Preference(
            student_id=test_stu.id,
            preferred_sections="1,2,3" 
        )
        sess.add(pref)
        sess.commit()
        print("📑 Preferences '1,2,3' added for S001.")

    except Exception as e:
        print(f"❌ Error during reset: {e}")
        sess.rollback()
    finally:
        sess.close()

if __name__ == "__main__":
    reset_and_seed()