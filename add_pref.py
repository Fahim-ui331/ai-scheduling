from database import SessionLocal
from data_models import Student, Section, Preference

sess = SessionLocal()

# 1. Get our test student
student = sess.query(Student).filter_by(student_id='1').first()

# 2. Get some section IDs to test with
# We'll take the first 3 section IDs and turn them into a string like "1,2,3"
sections = sess.query(Section).limit(3).all()
section_ids_string = ",".join([str(sec.id) for sec in sections])

# 3. Create the preference using the CORRECT column name
new_pref = Preference(
    student_id=student.id, 
    preferred_sections=section_ids_string
)

sess.add(new_pref)
sess.commit()

print(f"✅ Added preferences: {section_ids_string} for {student.name}")
sess.close()