import pandas as pd
import re
from pathlib import Path
from datetime import datetime
from database import init_db, SessionLocal
from data_models import Course, Section

def parse_uiu_time_v2(time_str):
    """
    Parses '08:30:AM - 09:50:AM' into ('08:30', '09:50')
    """
    if pd.isna(time_str) or str(time_str).strip() in ('-', '', 'nan'):
        return "00:00", "00:00"
    
    # Remove 'python' noise if present in the CSV data
    clean = str(time_str).replace('python', '').strip()
    
    try:
        # Split the start and end by the hyphen
        parts = clean.split('-')
        if len(parts) < 2:
            return "00:00", "00:00"

        # Standardize formats like '08:30:AM' to '08:30 AM' for parsing
        start_part = parts[0].strip().replace(':AM', ' AM').replace(':PM', ' PM')
        end_part = parts[1].strip().replace(':AM', ' AM').replace(':PM', ' PM')
        
        # Convert to 24-hour format (HH:MM)
        start_24 = datetime.strptime(start_part, '%I:%M %p').strftime('%H:%M')
        end_24 = datetime.strptime(end_part, '%I:%M %p').strftime('%H:%M')
        
        return start_24, end_24
    except Exception:
        return "00:00", "00:00"

def seed_from_csv(csv_path: Path):
    print("🚀 Starting Specialized UIU Data Ingestion...")
    init_db()  # Ensure tables are created in ai_schedule.db
    sess = SessionLocal()

    try:
        # 1. Load CSV, skipping the initial metadata index row
        df = pd.read_csv(csv_path, skiprows=1)

        # 2. Clean Column Headers (removes newlines/extra spaces)
        df.columns = [re.sub(r'\s+', ' ', str(c).strip()) for c in df.columns]
        
        # 3. Aggressive Data Cleaning
        # Remove rows where 'Course Code' is null
        df = df.dropna(subset=['Course Code'])
        # IMPORTANT: Remove the repeated header rows (SL, Program, Course Code...) that appear mid-CSV
        df = df[~df['Course Code'].str.contains("Course Code", na=False)]
        df = df[~df['Course Code'].str.contains("Code", na=False)]
        # Remove rows that are just header noise
        df = df[df['Course Code'] != 'SL']

        print(f"📊 Processing {len(df)} valid schedule entries...")

        # --- PASS 1: SEED COURSES ---
        unique_courses = df.drop_duplicates(subset=['Course Code'])
        for _, r in unique_courses.iterrows():
            c_code = str(r['Course Code']).strip()
            
            course = sess.query(Course).filter_by(course_code=c_code).first()
            if not course:
                course = Course(course_code=c_code)
            
            course.course_name = str(r['Title']).strip()
            
            # Auto-assign Department Code (Expanded to show more courses)
            if c_code.startswith("CSE"):
                course.department_code = "01"
            elif c_code.startswith("ACT") or c_code.startswith("BUS") or c_code.startswith("BDS") or c_code.startswith("BIO"):
                # Mapping these to '21' or '01' so they appear for the student
                course.department_code = "01" 
            else:
                course.department_code = "01"

            try:
                # Handle 'C redit' typo in CSV headers
                credit_val = r.get('C redit', r.get('Credit', 3))
                course.credits = int(float(str(credit_val).strip()))
            except:
                course.credits = 3
                
            sess.add(course)
        sess.commit()

        # --- PASS 2: SEED SECTIONS ---
        # Clear old sections and rebuild fresh to avoid duplicates
        sess.query(Section).delete()
        for _, r in df.iterrows():
            c_code = str(r['Course Code']).strip()
            course = sess.query(Course).filter_by(course_code=c_code).first()
            
            if not course:
                continue
            
            # Clean Room info (remove lab notes in brackets)
            room_raw = str(r['Room1']).split('(')[0].strip()
            
            # Build Day Pattern (e.g., Sat-Tue)
            d1 = str(r['Day1']).strip()
            d2 = str(r['Day2']).strip()
            
            # Handle empty/NaN Day2 for lab courses
            if d2 and d2 != '-' and d2.lower() != 'nan' and d2 != '':
                day_pattern = f"{d1}-{d2}"
            else:
                day_pattern = d1

            # Get BOTH start and end times
            s_time, e_time = parse_uiu_time_v2(r['Time1'])

            new_sec = Section(
                course_id=course.id,
                course_code=c_code,
                section_name=str(r['Section']).strip(),
                room=room_raw if room_raw != 'nan' and room_raw != '' else "TBA",
                day_pattern=day_pattern,
                start_time=s_time,
                end_time=e_time,
                capacity=40
            )
            sess.add(new_sec)
        
        sess.commit()
        print(f"✅ Ingestion Complete: {sess.query(Course).count()} Courses, {sess.query(Section).count()} Sections.")

    except Exception as e:
        print(f"❌ Ingestion Failed: {e}")
        sess.rollback()
    finally:
        sess.close()

if __name__ == "__main__":
    csv_filename = Path("class_schedule_combined.csv")
    if csv_filename.exists():
        seed_from_csv(csv_filename)
    else:
        print(f"❌ Error: {csv_filename} not found.")