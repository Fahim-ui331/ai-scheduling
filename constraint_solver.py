# constraint_solver.py
from typing import List, Dict
from ortools.sat.python import cp_model
from data_models import Section


def overlaps(s1: Section, s2: Section) -> bool:
    """Check if two sections overlap in day & time."""
    if s1.day != s2.day:
        return False
    return not (s1.end_time <= s2.start_time or s2.end_time <= s1.start_time)


def cp_refine_schedule(students, sections, initial_assignments):
    model = cp_model.CpModel()

    # Decision vars: x[stu][sec] ∈ {0,1}
    x = {
        stu.student_id: {
            sec.id: model.NewBoolVar(f"x_{stu.student_id}_{sec.id}")
            for sec in sections
        }
        for stu in students
    }

    # 1) Each student can choose at most one section
    for stu in students:
        model.Add(sum(x[stu.student_id][sec.id] for sec in sections) <= 1)

    # 2) Capacity constraint
    for sec in sections:
        model.Add(sum(x[stu.student_id][sec.id] for stu in students) <= sec.capacity)

    # 3) Faculty unavailable → section forbidden
    for sec in sections:
        if sec.faculty_id is None:
            for stu in students:
                model.Add(x[stu.student_id][sec.id] == 0)

    # 4) Time conflict (future multi-course extension)
    # single-course scheduling needs no pairwise conflict

    # Objective: stay close to GA assignment
    obj_terms = []
    for stu in students:
        preferred_sec = initial_assignments.get(stu.student_id)
        for sec in sections:
            if sec.id == preferred_sec:
                obj_terms.append(x[stu.student_id][sec.id])

    model.Maximize(sum(obj_terms))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10

    status = solver.Solve(model)
    result = {}

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        for stu in students:
            selected = None
            for sec in sections:
                if solver.Value(x[stu.student_id][sec.id]) == 1:
                    selected = sec.id
                    break
            result[stu.student_id] = selected
    else:
        result = {stu.student_id: None for stu in students}

    return result
