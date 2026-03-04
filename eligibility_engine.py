# eligibility_engine.py
from typing import Dict
from sqlalchemy.orm import Session
from data_models import Student, Course, Preference

def is_eligible(stu: Student) -> bool:
    """
    Determines if a student can participate in the scheduling process.
    If database fields are empty (None), it defaults to True.
    """
    payment = stu.payment_cleared if stu.payment_cleared is not None else True
    evaluation = stu.evaluation_done if stu.evaluation_done is not None else True
    
    return bool(payment and evaluation)

def passed_prereqs(stu_completed: set, target_course: Course) -> bool:
    """
    Checks if a student has completed the necessary prerequisite IDs 
    for a specific course.
    """
    if not target_course.prerequisites:
        return True
    
    # Extract IDs from the student's completed course set
    return all(pr.id in stu_completed for pr in target_course.prerequisites)

def priority_weight(stu: Student) -> float:
    """
    Calculates the priority for the Genetic Algorithm.
    - 1st Trimester (CGPA 0.0) = 0.1 (Base priority, usually default sections)
    - High Achievers (CGPA >= 3.5) = 1.0 (Top Priority)
    - Standard Students (CGPA > 0.0) = 0.5 (Normal Priority)
    """
    cgpa = stu.cgpa if stu.cgpa is not None else 0.0
    
    if cgpa == 0.0:
        return 0.1  # Freshman/Default status
    elif cgpa >= 3.5:
        return 1.0  # Merit Priority
    else:
        return 0.5  # Standard Priority

def make_eligibility_snapshot(sess: Session) -> Dict[str, dict]:
    """
    Creates a dictionary of all students and their scheduling status.
    This includes a 'is_freshman' flag for 1st trimester logic.
    """
    result = {}
    
    # Query all students from the database
    students = sess.query(Student).all()
    
    for s in students:
        # A student is a Freshman if it's their 1st trimester (Level 1) 
        # or if their CGPA is 0.0 because they haven't finished a term yet.
        cgpa_val = s.cgpa if s.cgpa is not None else 0.0
        level_val = getattr(s, 'level', 1) or 1
        
        is_freshman_status = (cgpa_val == 0.0 or level_val == 1)
        
        result[s.student_id] = {
            "eligible": is_eligible(s),
            "priority": priority_weight(s),
            "is_freshman": is_freshman_status,
            "level": level_val,
            "dept": getattr(s, 'department', 'General') or 'General',
            "cgpa": cgpa_val
        }
        
    return result