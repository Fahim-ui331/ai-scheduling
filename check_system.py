from database import SessionLocal, engine
from data_models import Base, Student, Section, Assignment, Preference

def check():
    print("--- 🔍 SYSTEM HEALTH REPORT ---")
    
    # 1. Check Database Connection
    try:
        sess = SessionLocal()
        # Ensure tables exist
        Base.metadata.create_all(bind=engine)
        print("✅ Database: Connected and Tables Verified")
        
        # 2. Check Data Counts
        print(f"   - Students: {sess.query(Student).count()}")
        print(f"   - Sections: {sess.query(Section).count()}")
        print(f"   - Preferences: {sess.query(Preference).count()}")
        print(f"   - Assignments: {sess.query(Assignment).count()}")
        
    except Exception as e:
        print(f"❌ Database Error: {e}")
    finally:
        sess.close()

    # 3. Check ML Model
    try:
        import joblib
        model = joblib.load('rf_demand.joblib')
        print("✅ ML Model: rf_demand.joblib loaded successfully")
    except:
        print("❌ ML Model: Could not load rf_demand.joblib")

if __name__ == "__main__":
    check()