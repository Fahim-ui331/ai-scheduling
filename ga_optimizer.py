import random
from typing import Dict, List
from data_models import Student, Section, Preference

class GAOptimizer:
    def __init__(self, sections: List[Section], prefs_map: Dict[str, Preference],
                 priomap: Dict[str, float], demand_weight: Dict[str, float]):
        """
        Initializes the Genetic Algorithm Optimizer with ML weights and Student Priorities.
        """
        self.sections = sections or []
        # CRITICAL FIX: Changed 'preferences' to 'prefs_map' to match your main_scheduler.py
        self.prefs_map = prefs_map or {}
        self.priomap = priomap or {}
        self.demand_weight = demand_weight or {}
        
        # Quick lookup for sections by ID
        self.sec_by_id = {s.id: s for s in self.sections}
        
        # Group sections by course_id for smarter mutation
        self.sections_by_course = {}
        for s in self.sections:
            if s.course_id not in self.sections_by_course:
                self.sections_by_course[s.course_id] = []
            self.sections_by_course[s.course_id].append(s)

    # ------------------------------------------------------
    # Helper: Time to Minutes conversion
    # ------------------------------------------------------
    def _to_min(self, t_str: str) -> int:
        try:
            # Handles HH:MM format
            h, m = map(int, str(t_str).strip().split(':'))
            return h * 60 + m
        except:
            return 0

    # ------------------------------------------------------
    # 1) Generate Random Individual (Full Routine)
    # ------------------------------------------------------
    def random_individual(self, students: List[Student]) -> Dict[str, List[int]]:
        indiv = {}
        for s in students:
            pref = self.prefs_map.get(s.student_id)
            if pref and pref.preferred_sections:
                try:
                    # Initialize student with their chosen preferences
                    wanted_ids = [int(x.strip()) for x in str(pref.preferred_sections).split(",") if x.strip()]
                    indiv[s.student_id] = wanted_ids
                except ValueError:
                    indiv[s.student_id] = []
            else:
                indiv[s.student_id] = []
        return indiv

    # ------------------------------------------------------
    # 2) Fitness Function (Evaluates Schedule Quality)
    # ------------------------------------------------------
    def fitness(self, indiv: Dict[str, List[int]], students: List[Student]) -> float:
        if not indiv:
            return 0.0

        total_score = 0.0

        for stu in students:
            assigned_ids = indiv.get(stu.student_id, [])
            if not assigned_ids:
                continue

            student_score = 0.0
            day_schedule = {}
            pref = self.prefs_map.get(stu.student_id)
            
            for sec_id in assigned_ids:
                sec = self.sec_by_id.get(sec_id)
                if not sec:
                    continue

                # --- ML Demand Weighting ---
                demand = self.demand_weight.get(sec.course_code, 1.0)
                student_score += 5.0 * demand

                # --- Constraint: Interval Time Conflict ---
                days = str(sec.day_pattern).split('-')
                s_start = self._to_min(sec.start_time)
                s_end = self._to_min(sec.end_time)
                
                conflict_found = False
                for day in days:
                    day = day.strip()
                    if day not in day_schedule:
                        day_schedule[day] = []
                    
                    for (exist_start, exist_end) in day_schedule[day]:
                        # Overlap Formula: (StartA < EndB) AND (EndA > StartB)
                        if s_start < exist_end and s_end > exist_start:
                            conflict_found = True
                            break
                    
                    if conflict_found: break
                    day_schedule[day].append((s_start, s_end))

                if conflict_found:
                    student_score -= 500.0  # Heavy penalty for time conflicts
                else:
                    student_score += 20.0  # Reward for valid sections

                # --- Preference Matching Reward ---
                # Fixed: Removed time_pref crash. Rewards based on preferred_sections.
                if pref and pref.preferred_sections:
                    if str(sec.id) in str(pref.preferred_sections):
                        student_score += 100.0  # High reward for user selection

            # --- Priority: CGPA Weighting ---
            priority = self.priomap.get(stu.student_id, 0.5)
            total_score += student_score * (1.0 + priority)

        return total_score

    # ------------------------------------------------------
    # 3) Crossover (Mixing Parent Solutions)
    # ------------------------------------------------------
    def crossover(self, p1: Dict[str, List[int]], p2: Dict[str, List[int]]) -> Dict[str, List[int]]:
        keys = list(p1.keys())
        if len(keys) < 2:
            return p1.copy()

        cut = random.randint(1, len(keys) - 1)
        child = {}
        for k in keys[:cut]:
            child[k] = list(p1[k])
        for k in keys[cut:]:
            child[k] = list(p2[k])
        return child

    # ------------------------------------------------------
    # 4) Mutation (Smarter Section Swaps)
    # ------------------------------------------------------
    def mutate(self, indiv: Dict[str, List[int]], rate=0.1):
        for stu_id, section_list in indiv.items():
            if random.random() < rate and section_list:
                idx = random.randrange(len(section_list))
                current_sec = self.sec_by_id.get(section_list[idx])
                
                if current_sec and current_sec.course_id in self.sections_by_course:
                    alternatives = self.sections_by_course[current_sec.course_id]
                    if len(alternatives) > 1:
                        new_sec = random.choice(alternatives)
                        section_list[idx] = new_sec.id

    # ------------------------------------------------------
    # 5) Run GA Engine
    # ------------------------------------------------------
    def run(self, students: List[Student], generations=50, pop_size=20):
        if not students or not self.sections:
            return {}

        population = [self.random_individual(students) for _ in range(pop_size)]

        for gen in range(generations):
            # Sorting by fitness score
            population.sort(key=lambda ind: self.fitness(ind, students), reverse=True)
            
            # Elitism: Keep the best 2 solutions
            next_gen = population[:2]

            while len(next_gen) < pop_size:
                # Tournament style parent selection
                parents = random.sample(population[:max(3, pop_size//2)], 2)
                child = self.crossover(parents[0], parents[1])
                self.mutate(child, rate=0.15)
                next_gen.append(child)

            population = next_gen
            
            if (gen + 1) % 10 == 0:
                print(f"   Generation {gen+1} | Best Global Fitness: {self.fitness(population[0], students):.2f}")

        return populatio