from flask import (
    Flask, render_template, request, redirect, 
    url_for, session, flash
)
from database import init_db, SessionLocal
from data_models import Student, Course, Assignment, Preference, Section
from main_scheduler import generate_schedule
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "UIU_SCHEDULER_SUPER_SECRET_KEY"

# Configuration for Profile Picture Uploads
UPLOAD_FOLDER = 'static/profile'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
# Create the directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route("/")
def home():
    if "student_id" not in session:
        return redirect(url_for("login"))
    
    sess = SessionLocal()
    try:
        session_sid = session.get("student_id")
        stu = sess.query(Student).filter_by(student_id=session_sid).first()
        if not stu:
            session.clear()
            return redirect(url_for("login"))

        assignments = sess.query(Assignment).filter_by(student_id=stu.id).all()
        return render_template("index.html", stu=stu, assignments=assignments)
    finally:
        sess.close()

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        sid = request.form.get("student_id")
        name = request.form.get("name")
        cgpa = request.form.get("cgpa")
        pwd = request.form.get("password")
        
        sess = SessionLocal()
        try:
            existing_stu = sess.query(Student).filter_by(student_id=sid).first()
            if existing_stu:
                return render_template("register.html", error="Student ID already exists!")

            new_stu = Student(
                student_id=sid,
                name=name,
                password=pwd,
                cgpa=float(cgpa) if cgpa else 0.0,
                payment_cleared=True,  # Set to True so you can test the AI immediately
                evaluation_done=True    # Set to True so you can test the AI immediately
            )
            sess.add(new_stu)
            sess.commit()
            flash("Account created! Please login.", "success")
            return redirect(url_for("login"))
        except Exception as e:
            return render_template("register.html", error="Database error: " + str(e))
        finally:
            sess.close()
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        sid = request.form.get("student_id")
        pwd = request.form.get("password")
        
        sess = SessionLocal()
        stu = sess.query(Student).filter_by(student_id=sid, password=pwd).first()
        if stu:
            session["student_id"] = sid
            sess.close()
            return redirect(url_for("home"))
        
        sess.close()
        flash("Invalid Credentials", "danger")
    return render_template("login.html")

from sqlalchemy.orm import joinedload

@app.route("/pre_registration", methods=["GET", "POST"])
def pre_registration():
    if "student_id" not in session:
        return redirect(url_for("login"))
    
    sess = SessionLocal()
    try:
        # 1. Fetch student and determine Department
        stu = sess.query(Student).filter_by(student_id=session['student_id']).first()
        if not stu:
            flash("Student record not found.", "danger")
            return redirect(url_for("login"))
            
        dept_code = stu.student_id[:2]  # Extracts '01' for CSE, '21' for BBA

        if request.method == "POST":
            selected_ids = request.form.getlist("selected_sections")
            
            if not selected_ids:
                flash("Please select at least one section!", "danger")
                return redirect(url_for("pre_registration"))

            # 2. Prerequisite Validation Logic
            for sid in selected_ids:
                section = sess.query(Section).filter_by(id=sid).first()
                if not section: continue
                
                course = section.course
                
                if course.prerequisite_id:
                    prereq_course = sess.query(Course).filter_by(id=course.prerequisite_id).first()
                    completed_list = stu.completed_courses.split(",") if stu.completed_courses else []
                    
                    if prereq_course.course_code not in completed_list:
                        flash(f"⚠️ Registration Failed: Please complete '{prereq_course.course_name}' first!", "danger")
                        return redirect(url_for("pre_registration"))

            # 3. Save to Preference Table
            pref = sess.query(Preference).filter_by(student_id=stu.id).first()
            if not pref:
                pref = Preference(student_id=stu.id)
            
            pref.preferred_sections = ",".join(selected_ids)
            sess.add(pref)
            sess.commit()
            flash("Departmental Courses Selected Successfully!", "success")
            return redirect(url_for("home"))

        # 4. GET Method: Filter courses by department code
        # IMPORTANT: Use joinedload(Course.sections) to prevent DetachedInstanceError in HTML
        courses = sess.query(Course).options(joinedload(Course.sections))\
            .filter(Course.department_code == dept_code).all()
        
        if not courses:
            courses = sess.query(Course).options(joinedload(Course.sections)).all()

        # Render template BEFORE closing the session
        return render_template("pre_registration.html", courses=courses, stu=stu)

    except Exception as e:
        sess.rollback()
        print(f"Error: {e}")
        flash("An error occurred during registration.", "danger")
        return redirect(url_for("home"))
    finally:
        # Session closes only after the template is rendered
        sess.close()   

@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "student_id" not in session:
        return redirect(url_for("login"))
    
    sess = SessionLocal()
    try:
        # Fetch the student record
        stu = sess.query(Student).filter_by(student_id=session['student_id']).first()

        if request.method == "POST":
            # Handle Profile Photo Upload
            if 'photo' in request.files:
                file = request.files['photo']
                if file.filename != '':
                    filename = secure_filename(f"{stu.student_id}.jpg")
                    # Ensure the upload folder exists
                    if not os.path.exists(app.config['UPLOAD_FOLDER']):
                        os.makedirs(app.config['UPLOAD_FOLDER'])
                    
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                    flash("Profile Photo Updated!", "success")
            return redirect(url_for("profile"))

        # --- CRITICAL FIX: Eager Loading ---
        # We use joinedload(Assignment.section) to fetch section details 
        # while the session is still active.
        assignments = sess.query(Assignment)\
            .options(joinedload(Assignment.section))\
            .filter_by(student_id=stu.id)\
            .all()

        # Render the template BEFORE closing the session or 
        # rely on the eager-loaded data.
        return render_template("profile.html", stu=stu, assignments=assignments)

    except Exception as e:
        print(f"❌ Profile Error: {e}")
        flash("An error occurred while loading your profile.", "danger")
        return redirect(url_for("dashboard"))
    
    finally:
        # Always close the session to prevent database lockups
        sess.close()
    return render_template("profile.html", stu=stu, assignments=assignments)



@app.route("/api/generate", methods=["POST"])
def api_generate():
    if "student_id" not in session:
        return redirect(url_for("login"))
    
    sess = SessionLocal()
    try:
        stu = sess.query(Student).filter_by(student_id=session.get("student_id")).first()
        
        # Call the scheduler with the student_id string
        from main_scheduler import generate_schedule
        generate_schedule(stu.student_id) 
        
        flash("AI Schedule generated successfully!", "success")
    except Exception as e:
        # This catches the 'raise e' from the scheduler and displays it in your red box
        flash(f"AI Error: {str(e)}", "danger")
    finally:
        sess.close()
        
    return redirect(url_for("home"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
    
    
@app.route("/add_preference/<int:course_id>", methods=["POST"])
def add_preference(course_id):
    sess = SessionLocal()
    # Get current student and their preference record
    # Add course_id to the comma-separated string in 'preferred_sections'
    # ...
    sess.commit()
    return redirect(url_for('pre_registration'))


@app.route("/upload_profile", methods=["POST"])
def upload_profile():
    if "student_id" not in session:
        return redirect(url_for("login"))
    
    if 'profile_pic' not in request.files:
        flash("No file part", "danger")
        return redirect(url_for('profile'))
        
    file = request.files['profile_pic']
    if file.filename == '':
        flash("No image selected", "danger")
        return redirect(url_for('profile'))

    if file:
        filename = secure_filename(f"{session['student_id']}_profile.png")
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Update student record in DB
        sess = SessionLocal()
        stu = sess.query(Student).filter_by(student_id=session['student_id']).first()
        stu.profile_pic = filename # Ensure this field exists in your Student model
        sess.commit()
        sess.close()
        
        flash("Profile picture updated!", "success")
        return redirect(url_for('profile'))

# 2. FIX: Dynamic Course Selection (Add/Remove)
@app.route("/update_preference/<int:section_id>/<string:action>", methods=["POST"])
def update_preference(section_id, action):
    if "student_id" not in session: return redirect(url_for("login"))
    
    sess = SessionLocal()
    stu = sess.query(Student).filter_by(student_id=session['student_id']).first()
    pref = sess.query(Preference).filter_by(student_id=stu.id).first()
    
    if not pref:
        pref = Preference(student_id=stu.id, preferred_sections="")
        sess.add(pref)
    
    current_list = pref.preferred_sections.split(",") if pref.preferred_sections else []
    current_list = [x for x in current_list if x.strip()]

    if action == "add":
        if str(section_id) not in current_list:
            if len(current_list) >= 5:
                flash("Maximum 5 courses allowed!", "warning")
            else:
                current_list.append(str(section_id))
    elif action == "remove":
        if str(section_id) in current_list:
            current_list.remove(str(section_id))

    pref.preferred_sections = ",".join(current_list)
    sess.commit()
    sess.close()
    return redirect(url_for('pre_registration'))

@app.route('/admin_overview')
def admin_overview():
    db = SessionLocal()
    # You MUST use .all() to get the list of data
    all_assignments = db.query(Assignment).all() 
    return render_template('admin_overview.html', assignments=all_assignments)
