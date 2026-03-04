# seed_from_combined_csv.py

import csv
from sqlalchemy.orm import Session
from database import SessionLocal, init_db
from data_models import Course, Section

CSV_PATH = "class_schedule_clean.csv"


def clean(text):
    if text is None:
        return ""
    return str(text).replace("\n", " ").replace("\r", " ").strip()


def load_csv_rows():
    rows = []
    with open(CSV_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            rows.append({
                "course_code": clean(row["Course Code"]),
                "title": clean(row["Title"]),
                "section": clean(row["Section"]),
                "day1": clean(row["Day1"]),
                "day2": clean(row["Day2"]),
                "time1": clean(row["Time1"]),
                "time2": clean(row["Time2"]),
                "room1": clean(row["Room1"]),
                "room2": clean(row["Room2"]),
            })
    return rows


def split_time_range(t):
    """Convert '08:30:AM - 09:50:AM' into ('08:30 AM', '09:50 AM')"""
    if not t or "-" not in t:
        return "", ""
    parts = t.replace(" ", "").split("-")
    try:
        return parts[0].replace(":", ":"), parts[1]
    except:
        return "", ""


def seed_csv():
    sess: Session = SessionLocal()

    print("🔄 Loading CSV...")
    rows = load_csv_rows()

    print("📌 Cleaning old data")
    sess.query(Section).delete()
    sess.query(Course).delete()
    sess.commit()

    course_cache = {}

    print("📥 Inserting courses + sections...")

    for r in rows:

        code = r["course_code"]
        title = r["title"]

        # Create course only once
        if code not in course_cache:
            course = Course(id=code, title=title)
            sess.add(course)
            sess.flush()  # to get course.id
            course_cache[code] = course.id

        course_id_fk = course_cache[code]

        # Prepare section times
        start1, end1 = split_time_range(r["time1"])
        start2, end2 = split_time_range(r["time2"])

        # Insert section for Day1
        if r["day1"]:
            sec = Section(
                course_id=course_id_fk,
                code=r["section"],
                day=r["day1"],
                start_time=start1,
                end_time=end1,
                room=r["room1"]
            )
            sess.add(sec)

        # Insert section for Day2
        if r["day2"]:
            sec2 = Section(
                course_id=course_id_fk,
                code=r["section"],
                day=r["day2"],
                start_time=start2,
                end_time=end2,
                room=r["room2"]
            )
            sess.add(sec2)

    sess.commit()
    sess.close()
    print("✅ CSV successfully imported into SQLAlchemy tables!")
    print("🎉 Scheduler can now run without errors.")


if __name__ == "__main__":
    init_db()
    seed_csv()
