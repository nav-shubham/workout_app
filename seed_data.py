from models import db, Exercise, WorkoutTemplate, TemplateExercise, WeekPlan

DEFAULT_EXERCISES = [
    # Reps-based
    {"name": "Pull-ups", "type": "reps", "muscle_group": "Back", "notes": "Standard overhand grip on pull-up bar, chest to bar"},
    {"name": "Chin-ups", "type": "reps", "muscle_group": "Back", "notes": "Underhand grip, high bicep and lat recruitment"},
    {"name": "Dips", "type": "reps", "muscle_group": "Chest", "notes": "Parallel bar dips, full depth with shoulders below elbows"},
    {"name": "Push-ups", "type": "reps", "muscle_group": "Chest", "notes": "Standard floor push-ups, strict hollow body, full lockout"},
    {"name": "Diamond Push-ups", "type": "reps", "muscle_group": "Arms", "notes": "Hands in diamond/triangle shape, triceps focus"},
    {"name": "Pike Push-ups", "type": "reps", "muscle_group": "Shoulders", "notes": "Hips high in pike position, overhead pressing strength"},
    {"name": "Inverted Rows", "type": "reps", "muscle_group": "Back", "notes": "Horizontal pulling on low bar or suspension trainer"},
    {"name": "Resistance Band Pull-Aparts", "type": "reps", "muscle_group": "Shoulders", "notes": "Warmup and rear delt health, arms straight"},
    {"name": "Resistance Band Face Pulls", "type": "reps", "muscle_group": "Shoulders", "notes": "Band anchored high, pull to face/ears with external rotation"},
    {"name": "Hanging Knee Raises", "type": "reps", "muscle_group": "Core", "notes": "Hang from bar, pull knees toward chest with zero swing"},
    {"name": "Hanging Leg Raises", "type": "reps", "muscle_group": "Core", "notes": "Hang from bar, raise straight legs to 90 degrees or bar"},
    {"name": "Bodyweight Squats", "type": "reps", "muscle_group": "Legs", "notes": "Deep bodyweight squats, chest tall"},
    {"name": "Bulgarian Split Squats", "type": "reps", "muscle_group": "Legs", "notes": "Rear foot elevated on bench/chair, single-leg focus"},
    {"name": "Walking Lunges", "type": "reps", "muscle_group": "Legs", "notes": "Controlled lunges with torso upright"},
    {"name": "Calf Raises", "type": "reps", "muscle_group": "Legs", "notes": "Elevated on step for full stretch and peak contraction"},

    # Time-based
    {"name": "Plank", "type": "time", "muscle_group": "Core", "notes": "Forearm plank, glutes squeezed, posterior pelvic tilt"},
    {"name": "Side Plank", "type": "time", "muscle_group": "Core", "notes": "Lateral core stability, switch sides"},
    {"name": "Dead Hang", "type": "time", "muscle_group": "Back", "notes": "Active/passive hang on pull-up bar for grip and shoulder decompression"},
    {"name": "Hollow Body Hold", "type": "time", "muscle_group": "Core", "notes": "Lower back flat to ground, arms and legs extended low"},
    {"name": "Wall Handstand Hold", "type": "time", "muscle_group": "Shoulders", "notes": "Stomach-to-wall handstand hold, pushing through shoulders"},

    # Weighted / Optional-load
    {"name": "Weighted Pull-ups", "type": "weighted", "muscle_group": "Back", "notes": "Pull-ups with dip belt, weighted vest, or dumbbell between feet"},
    {"name": "Weighted Dips", "type": "weighted", "muscle_group": "Chest", "notes": "Dips with dip belt or weighted vest"},
    {"name": "Band-Assisted Pull-ups", "type": "weighted", "muscle_group": "Back", "notes": "Band looped on bar to assist pull-up progression"},
    {"name": "Band Resistance Rows", "type": "weighted", "muscle_group": "Back", "notes": "Seated or standing rows against heavy resistance band"},
    {"name": "Weighted Push-ups", "type": "weighted", "muscle_group": "Chest", "notes": "Push-ups with weighted vest or plate on upper back"}
]


def seed_database():
    # 1. Seed Exercises
    created_exercises = {}
    for item in DEFAULT_EXERCISES:
        ex = Exercise.query.filter_by(name=item["name"]).first()
        if not ex:
            ex = Exercise(
                name=item["name"],
                type=item["type"],
                muscle_group=item["muscle_group"],
                notes=item["notes"]
            )
            db.session.add(ex)
            db.session.flush()
        created_exercises[ex.name] = ex

    # 2. Seed Default Templates if none exist
    template_a = WorkoutTemplate.query.filter_by(name="Full Body A (Pull & Dip Focus)").first()
    if not template_a:
        template_a = WorkoutTemplate(
            name="Full Body A (Pull & Dip Focus)",
            notes="Primary focus on vertical pulling (pull-ups) and dips with lower body and core."
        )
        db.session.add(template_a)
        db.session.flush()

        # Warmup
        exercises_warmup = [
            ("Resistance Band Pull-Aparts", 2, 15, 0),
            ("Dead Hang", 2, 30, 1),
            ("Bodyweight Squats", 2, 15, 2)
        ]
        # Main
        exercises_main = [
            ("Pull-ups", 4, 8, 0),
            ("Dips", 4, 10, 1),
            ("Bulgarian Split Squats", 3, 10, 2),
            ("Hanging Knee Raises", 3, 12, 3)
        ]
        # Finisher
        exercises_finisher = [
            ("Push-ups", 2, 20, 0),
            ("Plank", 2, 60, 1)
        ]

        for sec, ex_list in [("warmup", exercises_warmup), ("main", exercises_main), ("finisher", exercises_finisher)]:
            for name, sets, target, idx in ex_list:
                if name in created_exercises:
                    te = TemplateExercise(
                        template_id=template_a.id,
                        exercise_id=created_exercises[name].id,
                        section=sec,
                        target_sets=sets,
                        target_reps_or_seconds=target,
                        order_index=idx
                    )
                    db.session.add(te)

    template_b = WorkoutTemplate.query.filter_by(name="Full Body B (Row & Push Focus)").first()
    if not template_b:
        template_b = WorkoutTemplate(
            name="Full Body B (Row & Push Focus)",
            notes="Focus on horizontal pulling (inverted rows) and push-up progressions."
        )
        db.session.add(template_b)
        db.session.flush()

        exercises_warmup = [
            ("Resistance Band Face Pulls", 2, 15, 0),
            ("Dead Hang", 2, 30, 1)
        ]
        exercises_main = [
            ("Inverted Rows", 4, 10, 0),
            ("Diamond Push-ups", 4, 12, 1),
            ("Pike Push-ups", 3, 8, 2),
            ("Walking Lunges", 3, 15, 3)
        ]
        exercises_finisher = [
            ("Hollow Body Hold", 3, 40, 0)
        ]

        for sec, ex_list in [("warmup", exercises_warmup), ("main", exercises_main), ("finisher", exercises_finisher)]:
            for name, sets, target, idx in ex_list:
                if name in created_exercises:
                    te = TemplateExercise(
                        template_id=template_b.id,
                        exercise_id=created_exercises[name].id,
                        section=sec,
                        target_sets=sets,
                        target_reps_or_seconds=target,
                        order_index=idx
                    )
                    db.session.add(te)

    # 3. Ensure WeekPlan has 7 rows (Mon-Sun: 0 to 6)
    # Default split:
    # Monday: Full Body A
    # Tuesday: Rest
    # Wednesday: Full Body B
    # Thursday: Rest
    # Friday: Full Body A
    # Saturday: Rest / Optional
    # Sunday: Rest
    for day in range(7):
        wp = WeekPlan.query.filter_by(day_of_week=day).first()
        if not wp:
            t_id = None
            if day == 0:  # Mon
                t_id = template_a.id if template_a else None
            elif day == 2:  # Wed
                t_id = template_b.id if template_b else None
            elif day == 4:  # Fri
                t_id = template_a.id if template_a else None
            
            wp = WeekPlan(day_of_week=day, template_id=t_id)
            db.session.add(wp)

    db.session.commit()
