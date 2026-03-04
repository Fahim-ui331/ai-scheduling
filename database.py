from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

# 1. Define the DB URI
DB_URI = "sqlite:///ai_schedule.db"   

# 2. Create the Engine
engine = create_engine(DB_URI, echo=False, future=True, connect_args={"check_same_thread": False})

# 3. Create SessionLocal
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# 4. Define Base HERE to stop the circular import loop
Base = declarative_base()

def init_db():
    """Initializes the database by creating all tables."""
    # Local import to avoid circular dependency at the top of the file
    import data_models 
    Base.metadata.create_all(bind=engine)
    print("Database tables initialized.")

# --- Utility data accessors (query helpers) ---

def get_all_students(sess):
    from data_models import Student
    return sess.query(Student).all()

def get_all_sections(sess):
    from data_models import Section
    return sess.query(Section).all()

def get_student_preferences(sess, student_ids=None):
    from data_models import Preference
    q = sess.query(Preference)
    if student_ids:
        q = q.filter(Preference.student_id.in_(student_ids))
    return q.all()

def add_password_column():
    """Maintenance function to manually add columns if needed."""
    from sqlalchemy import text
    with engine.connect() as conn:
        try:
            # Note: For SQLite, password column is added as TEXT
            conn.execute(text("ALTER TABLE students ADD COLUMN password TEXT"))
            conn.commit()
            print("Password column added successfully.")
        except Exception as e:
            print("Password column already exists or error:", e)