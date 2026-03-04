from database import SessionLocal
from data_models import Student, Section, Assignment, Preference, Course
from ga_optimizer import GAOptimizer
from prediction_engine import get_all_demand_predictions
from eligibility_engine import is_eligible

def generate_schedule(student_id=None):
    """
    Main logic to run the Genetic Algorithm for eligible students.
    Handles Freshmen (GPA 0.0) with Default Blocks and 
    Senior Students with AI Optimization.
    """
    sess = SessionLocal()
    try:
        # 1. Cleanup
        if student_id:
            stu = sess.query(Student).filter_by(student_id=student_id).first()
            if stu:
                sess.query(Assignment).filter_by(student_id=stu.id).delete()
        else:
            sess.query(Assignment).delete()

        # 2. Gather Resources
        sections = sess.query(Section).all()
        if not sections:
            print("❌ Error: No sections available in database.")
            return

        # 3. Process Students by Category
        all_students = sess.query(Student).all()
        ready_students = [] # For AI Optimization
        automated_assignments = 0

        print(f"🔍 Checking eligibility for {len(all_students)} students...")

        for s in all_students:
            if student_id and s.student_id != student_id:
                continue
            
            # Check basic eligibility (Payment/Evaluation)
            if not is_eligible(s):
                print(f"⚠️ Skipping {s.name}: Ineligible (Check payment/eval).")
                continue

            # --- UNIVERSITY CONTROL LOGIC ---
            if s.cgpa == 0.0:
                print(f"📘 Assigning Default Block to Freshman: {s.name}")
                # Assign first 3 sections as a 'Default Block' for 1st Trimester
                default_sections = sections[:3] 
                for ds in default_sections:
                    new_assign = Assignment(student_id=s.id, section_id=ds.id, is_ai_generated=False)
                    sess.add(new_assign)
                automated_assignments += 1
            else:
                # Only students with preferences can be optimized
                p = sess.query(Preference).filter_by(student_id=s.id).first()
                if p:
                    print(f"🧠 Adding to AI Queue: {s.name} (Merit: {s.cgpa})")
                    ready_students.append(s)
                else:
                    print(f"⚠️ Skipping {s.name}: No preferences found.")

        # 4. Run AI for Merit-Based Students
        best_solution = {}
        if ready_students:
            # Map Preferences and Priorities for GA
            prefs_map = {s.student_id: sess.query(Preference).filter_by(student_id=s.id).first() for s in ready_students}
            prio_map = {s.student_id: (s.cgpa / 4.0) for s in ready_students}
            
            print("🧠 ML Engine: Calculating course demand weights...")
            try:
                demand_weights = get_all_demand_predictions()
            except:
                demand_weights = {}

            ga = GAOptimizer(sections, prefs_map, prio_map, demand_weight=demand_weights)
            print(f"🚀 AI Optimizer: Processing {len(ready_students)} students...")
            best_solution = ga.run(ready_students)

            # 5. Save AI Results
            for student_uid, section_ids in best_solution.items():
                stu_rec = sess.query(Student).filter_by(student_id=student_uid).first()
                if stu_rec and section_ids:
                    # Ensure section_ids is a list
                    if isinstance(section_ids, str):
                        section_ids = [sid.strip() for sid in section_ids.split(',') if sid.strip()]
                    elif not isinstance(section_ids, list):
                        section_ids = [section_ids]
                    
                    for sid in section_ids:
                        new_assign = Assignment(student_id=stu_rec.id, section_id=int(sid), is_ai_generated=True)
                        sess.add(new_assign)

        sess.commit()
        print("-" * 30)
        print(f"✅ PROCESS COMPLETE")
        print(f"   - Freshmen (Default): {automated_assignments}")
        print(f"   - Seniors (AI Optimized): {len(best_solution)}")
        print("-" * 30)

    except Exception as e:
        sess.rollback()
        print(f"❌ Scheduler Crash: {str(e)}")
    finally:
        sess.close()

if __name__ == "__main__":
    generate_schedule()