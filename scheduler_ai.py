import random

class GeneticScheduler:
    def __init__(self, course_groups, generations=50, pop_size=20):
        """
        course_groups: Dictionary where keys are course_ids 
                      and values are lists of Section objects.
        """
        self.course_groups = course_groups
        self.generations = generations
        self.pop_size = pop_size

    def check_conflict(self, s1, s2):
        """
        Returns True if two sections overlap in time and day.
        Now handles partial overlaps (e.g., 11:00 AM start vs 11:30 AM end).
        """
        # 1. Check for Day overlap
        days1 = set(str(s1.day_pattern).split('-'))
        days2 = set(str(s2.day_pattern).split('-'))
        common_days = days1.intersection(days2)
        
        if not common_days:
            return False

        # 2. Helper to convert "HH:MM" (e.g., "08:30") to total minutes
        def to_min(t_str):
            try:
                h, m = map(int, str(t_str).strip().split(':'))
                return h * 60 + m
            except (ValueError, AttributeError):
                return 0

        # 3. Get numerical start and end times in minutes
        s1_start = to_min(s1.start_time)
        s1_end = to_min(s1.end_time)
        s2_start = to_min(s2.start_time)
        s2_end = to_min(s2.end_time)

        # 4. Logical Interval Overlap Check:
        # A conflict exists if (StartA < EndB) AND (EndA > StartB)
        if s1_start < s2_end and s1_end > s2_start:
            return True
            
        return False

    def calculate_fitness(self, individual):
        """Calculates fitness: 1.0 is perfect (no conflicts)."""
        conflicts = 0
        n = len(individual)
        
        for i in range(n):
            for j in range(i + 1, n):
                if self.check_conflict(individual[i], individual[j]):
                    conflicts += 1
        
        # Fitness approaches 1.0 as conflicts reach 0
        return 1.0 / (1.0 + conflicts)

    def solve(self):
        """Runs the Genetic Algorithm to find a conflict-free individual."""
        if not self.course_groups:
            return []

        # 1. Initialize Population: Pick one random section for each course
        population = []
        for _ in range(self.pop_size):
            individual = []
            for course_id, sections in self.course_groups.items():
                if sections:
                    individual.append(random.choice(sections))
            if individual:
                population.append(individual)

        if not population:
            return []

        # 2. Evolution Loop
        for gen in range(self.generations):
            # Sort population by fitness (highest first)
            population = sorted(population, key=lambda x: self.calculate_fitness(x), reverse=True)
            
            # Stop if we found a perfect schedule
            if self.calculate_fitness(population[0]) == 1.0:
                print(f"✨ Conflict-free schedule found at Generation {gen}")
                break 

            # Elitism: Carry over the top 2
            next_gen = population[:2]
            
            # 3. Crossover & Mutation
            while len(next_gen) < self.pop_size:
                # Selection: Use a copy of a top individual to avoid original data modification
                parent = list(random.choice(population[:5]))
                
                child = []
                for sec in parent:
                    # Mutation: 20% chance to swap a section for another in the same course
                    if random.random() < 0.2:
                        possible_sections = self.course_groups[sec.course_id]
                        child.append(random.choice(possible_sections))
                    else:
                        child.append(sec)
                
                next_gen.append(child)
            
            population = next_gen

        return population[0]