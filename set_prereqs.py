from database import SessionLocal
from data_models import Course

def set_uiu_prerequisites():
    sess = SessionLocal()
    print("🔗 Connecting Course Prerequisites...")

    # Mapping: Course Code -> Its Prerequisite Course Code
    # Adjust these based on your university's actual curriculum
    prereq_map = {
        "CSE 1115": "CSE 1111",  # OOP requires Structured Programming
        "CSE 1112": "CSE 1111",  # SPL Lab requires SPL Theory
        "ACT 2111": "BDS 1201",  # Example: Accounting requires History (just for testing)
    }

    count = 0
    for course_code, prereq_code in prereq_map.items():
        course = sess.query(Course).filter_by(course_code=course_code).first()
        prereq = sess.query(Course).filter_by(course_code=prereq_code).first()

        if course and prereq:
            course.prerequisite_id = prereq.id
            print(f"✅ Set: {course_code} now requires {prereq_code}")
            count += 1
        else:
            print(f"⚠️ Could not find {course_code} or {prereq_code} in database.")

    sess.commit()
    sess.close()
    print(f"✨ Successfully linked {count} prerequisites.")

if __name__ == "__main__":
    set_uiu_prerequisites()