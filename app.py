import os
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from models import db, Exercise, WorkoutTemplate, TemplateExercise, WeekPlan, WorkoutSession, SessionSet, BodyweightLog
from seed_data import seed_database

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'calisthenics-workout-secret-key-2026'
    
    db_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'database.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    with app.app_context():
        db.create_all()
        # Seed initial data if exercises or templates are empty
        if Exercise.query.count() == 0 or WeekPlan.query.count() < 7:
            seed_database()

    DAYS_OF_WEEK = [
        {"index": 0, "name": "Monday", "short": "Mon"},
        {"index": 1, "name": "Tuesday", "short": "Tue"},
        {"index": 2, "name": "Wednesday", "short": "Wed"},
        {"index": 3, "name": "Thursday", "short": "Thu"},
        {"index": 4, "name": "Friday", "short": "Fri"},
        {"index": 5, "name": "Saturday", "short": "Sat"},
        {"index": 6, "name": "Sunday", "short": "Sun"},
    ]

    def get_last_performance_summary(exercise_id, current_session_id=None):
        """Finds the most recent completed performance for an exercise prior to current session."""
        query = SessionSet.query.join(WorkoutSession).filter(
            SessionSet.exercise_id == exercise_id
        )
        if current_session_id:
            query = query.filter(WorkoutSession.id != current_session_id)
        
        # Get latest session where this exercise was logged
        last_set = query.order_by(WorkoutSession.date.desc(), SessionSet.id.desc()).first()
        if not last_set:
            return None
        
        # Get all sets from that same session for this exercise
        prev_session_id = last_set.session_id
        prev_sets = SessionSet.query.filter_by(session_id=prev_session_id, exercise_id=exercise_id).order_by(SessionSet.set_number).all()
        
        reps_or_secs = [f"{s.reps_or_seconds_done}" + (f" ({s.difficulty_note})" if s.difficulty_note else "") for s in prev_sets]
        max_val = max(s.reps_or_seconds_done for s in prev_sets) if prev_sets else 0
        date_str = last_set.session.date.strftime("%b %d") if last_set.session and last_set.session.date else ""
        
        return {
            "date": date_str,
            "max": max_val,
            "sets_display": ", ".join(reps_or_secs),
            "count": len(prev_sets)
        }

    def calculate_streak():
        """Calculates consecutive days with completed workouts ending today or yesterday."""
        sessions = WorkoutSession.query.filter_by(completed=True).order_by(WorkoutSession.date.desc()).all()
        if not sessions:
            return 0
        
        session_dates = {s.date.date() for s in sessions if s.date}
        today = date.today()
        
        # Check streak starting from today, or yesterday if today not worked out yet
        check_date = today
        if check_date not in session_dates:
            check_date = today - timedelta(days=1)
            if check_date not in session_dates:
                return 0

        streak = 0
        while check_date in session_dates:
            streak += 1
            check_date -= timedelta(days=1)
            
        return streak

    # -----------------------------
    # 1. Dashboard
    # -----------------------------
    @app.route('/')
    def dashboard():
        today = date.today()
        weekday_idx = today.weekday()  # 0: Mon, 6: Sun
        
        # Today's week plan assignment
        today_plan = WeekPlan.query.filter_by(day_of_week=weekday_idx).first()
        assigned_template = today_plan.template if today_plan and today_plan.template else None
        
        # Check if user already logged/is currently in a session today
        today_sessions = WorkoutSession.query.filter(
            db.func.date(WorkoutSession.date) == today.isoformat()
        ).order_by(WorkoutSession.date.desc()).all()
        
        active_session = next((s for s in today_sessions if not s.completed), None)
        completed_today = any(s.completed for s in today_sessions)
        
        # Streak and total stats
        streak = calculate_streak()
        total_workouts = WorkoutSession.query.filter_by(completed=True).count()
        
        # Bodyweight latest & trend
        latest_bw = BodyweightLog.query.order_by(BodyweightLog.date.desc(), BodyweightLog.id.desc()).first()
        prev_bw = None
        bw_diff = None
        if latest_bw:
            prev_bw = BodyweightLog.query.filter(BodyweightLog.id != latest_bw.id).order_by(BodyweightLog.date.desc(), BodyweightLog.id.desc()).first()
            if prev_bw:
                bw_diff = round(latest_bw.weight_kg - prev_bw.weight_kg, 1)

        # Recent 7 bodyweight logs for dashboard sparkline
        recent_bws = BodyweightLog.query.order_by(BodyweightLog.date.asc()).limit(14).all()
        
        # All templates for quick start
        all_templates = WorkoutTemplate.query.order_by(WorkoutTemplate.name).all()
        
        # Weekly schedule snapshot
        week_plans = WeekPlan.query.order_by(WeekPlan.day_of_week).all()
        week_schedule = []
        for d in DAYS_OF_WEEK:
            wp = next((p for p in week_plans if p.day_of_week == d["index"]), None)
            week_schedule.append({
                "name": d["name"],
                "short": d["short"],
                "index": d["index"],
                "is_today": d["index"] == weekday_idx,
                "template": wp.template if wp and wp.template else None
            })

        return render_template(
            'dashboard.html',
            today=today,
            weekday_name=DAYS_OF_WEEK[weekday_idx]["name"],
            assigned_template=assigned_template,
            active_session=active_session,
            completed_today=completed_today,
            streak=streak,
            total_workouts=total_workouts,
            latest_bw=latest_bw,
            bw_diff=bw_diff,
            recent_bws=recent_bws,
            all_templates=all_templates,
            week_schedule=week_schedule
        )

    # -----------------------------
    # 2. Exercise Library
    # -----------------------------
    @app.route('/library', methods=['GET', 'POST'])
    def library():
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            ex_type = request.form.get('type', 'reps').strip()
            muscle_group = request.form.get('muscle_group', '').strip()
            notes = request.form.get('notes', '').strip()

            if not name:
                flash("Exercise name cannot be empty.", "danger")
                return redirect(url_for('library'))

            existing = Exercise.query.filter(db.func.lower(Exercise.name) == name.lower()).first()
            if existing:
                flash(f"An exercise named '{name}' already exists.", "warning")
                return redirect(url_for('library'))

            new_ex = Exercise(name=name, type=ex_type, muscle_group=muscle_group, notes=notes)
            db.session.add(new_ex)
            db.session.commit()
            flash(f"Added exercise '{name}'.", "success")
            return redirect(url_for('library'))

        # GET request
        filter_type = request.args.get('type', '')
        filter_muscle = request.args.get('muscle_group', '')
        search_query = request.args.get('q', '').strip()

        query = Exercise.query
        if filter_type:
            query = query.filter_by(type=filter_type)
        if filter_muscle:
            query = query.filter_by(muscle_group=filter_muscle)
        if search_query:
            query = query.filter(Exercise.name.ilike(f"%{search_query}%"))

        exercises = query.order_by(Exercise.muscle_group, Exercise.name).all()
        muscle_groups = sorted(list(set(e.muscle_group for e in Exercise.query.all() if e.muscle_group)))

        return render_template(
            'library.html',
            exercises=exercises,
            muscle_groups=muscle_groups,
            filter_type=filter_type,
            filter_muscle=filter_muscle,
            search_query=search_query
        )

    @app.route('/library/<int:exercise_id>/edit', methods=['POST'])
    def edit_exercise(exercise_id):
        ex = db.get_or_404(Exercise, exercise_id)
        name = request.form.get('name', '').strip()
        ex_type = request.form.get('type', 'reps').strip()
        muscle_group = request.form.get('muscle_group', '').strip()
        notes = request.form.get('notes', '').strip()

        if not name:
            flash("Exercise name cannot be empty.", "danger")
            return redirect(url_for('library'))

        # Check duplicate
        existing = Exercise.query.filter(db.func.lower(Exercise.name) == name.lower(), Exercise.id != exercise_id).first()
        if existing:
            flash(f"Another exercise named '{name}' already exists.", "warning")
            return redirect(url_for('library'))

        ex.name = name
        ex.type = ex_type
        ex.muscle_group = muscle_group
        ex.notes = notes
        db.session.commit()
        flash(f"Updated exercise '{ex.name}'.", "success")
        return redirect(url_for('library'))

    @app.route('/library/<int:exercise_id>/delete', methods=['POST'])
    def delete_exercise(exercise_id):
        ex = db.get_or_404(Exercise, exercise_id)
        name = ex.name
        db.session.delete(ex)
        db.session.commit()
        flash(f"Deleted exercise '{name}'.", "info")
        return redirect(url_for('library'))

    # -----------------------------
    # 3. Workout Templates
    # -----------------------------
    @app.route('/templates')
    def templates_list():
        templates = WorkoutTemplate.query.order_by(WorkoutTemplate.name).all()
        return render_template('templates_list.html', templates=templates)

    @app.route('/templates/new')
    def template_new():
        exercises = Exercise.query.order_by(Exercise.name).all()
        return render_template('templates_builder.html', template=None, exercises=exercises)

    @app.route('/templates/<int:template_id>/edit')
    def template_edit(template_id):
        template = db.get_or_404(WorkoutTemplate, template_id)
        exercises = Exercise.query.order_by(Exercise.name).all()
        return render_template('templates_builder.html', template=template, exercises=exercises)

    @app.route('/templates/save', methods=['POST'])
    def template_save():
        data = request.get_json(silent=True)
        if not data:
            # Fallback to form data if not JSON
            data = request.form

        template_id = data.get('id')
        name = data.get('name', '').strip()
        notes = data.get('notes', '').strip()
        exercises_data = data.get('exercises', [])

        if not name:
            if request.is_json:
                return jsonify({'success': False, 'error': 'Template name is required.'}), 400
            flash("Template name is required.", "danger")
            return redirect(url_for('templates_list'))

        if template_id:
            template = db.get_or_404(WorkoutTemplate, int(template_id))
            template.name = name
            template.notes = notes
            # Clear existing exercises and re-add
            TemplateExercise.query.filter_by(template_id=template.id).delete()
        else:
            template = WorkoutTemplate(name=name, notes=notes)
            db.session.add(template)
            db.session.flush()

        # Add exercises
        for idx, item in enumerate(exercises_data):
            ex_id = int(item.get('exercise_id'))
            sec = item.get('section', 'main')
            sets = int(item.get('target_sets', 3))
            reps_secs = int(item.get('target_reps_or_seconds', 10))
            order = int(item.get('order_index', idx))

            te = TemplateExercise(
                template_id=template.id,
                exercise_id=ex_id,
                section=sec,
                target_sets=sets,
                target_reps_or_seconds=reps_secs,
                order_index=order
            )
            db.session.add(te)

        db.session.commit()

        if request.is_json:
            return jsonify({'success': True, 'template_id': template.id, 'redirect_url': url_for('templates_list')})

        flash(f"Template '{template.name}' saved successfully!", "success")
        return redirect(url_for('templates_list'))

    @app.route('/templates/<int:template_id>/delete', methods=['POST'])
    def template_delete(template_id):
        template = db.get_or_404(WorkoutTemplate, template_id)
        name = template.name
        db.session.delete(template)
        db.session.commit()
        flash(f"Template '{name}' deleted.", "info")
        return redirect(url_for('templates_list'))

    # -----------------------------
    # 4. Week Plan
    # -----------------------------
    @app.route('/week-plan', methods=['GET', 'POST'])
    def week_plan():
        if request.method == 'POST':
            # Form submits template selection for day_0 through day_6
            for day in range(7):
                template_val = request.form.get(f'day_{day}', '').strip()
                t_id = int(template_val) if template_val and template_val.isdigit() else None
                
                wp = WeekPlan.query.filter_by(day_of_week=day).first()
                if wp:
                    wp.template_id = t_id
                else:
                    wp = WeekPlan(day_of_week=day, template_id=t_id)
                    db.session.add(wp)

            db.session.commit()
            flash("Weekly schedule saved successfully!", "success")
            return redirect(url_for('week_plan'))

        # GET request
        week_plans = WeekPlan.query.order_by(WeekPlan.day_of_week).all()
        plans_by_day = {wp.day_of_week: wp.template_id for wp in week_plans}
        templates = WorkoutTemplate.query.order_by(WorkoutTemplate.name).all()

        schedule = []
        for d in DAYS_OF_WEEK:
            schedule.append({
                "index": d["index"],
                "name": d["name"],
                "short": d["short"],
                "current_template_id": plans_by_day.get(d["index"])
            })

        return render_template('week_plan.html', schedule=schedule, templates=templates)

    # -----------------------------
    # 5. Workout Logger & Sessions
    # -----------------------------
    @app.route('/session/new')
    def session_new():
        template_id_arg = request.args.get('template_id')
        template_id = None
        
        if template_id_arg == 'freestyle':
            template_id = None
        elif template_id_arg and template_id_arg.isdigit():
            template_id = int(template_id_arg)
        else:
            # Default to today's assigned template
            weekday_idx = date.today().weekday()
            plan = WeekPlan.query.filter_by(day_of_week=weekday_idx).first()
            if plan and plan.template_id:
                template_id = plan.template_id

        # Create session
        session = WorkoutSession(
            template_id=template_id,
            date=datetime.now(),
            completed=False
        )
        db.session.add(session)
        db.session.commit()

        return redirect(url_for('session_log', session_id=session.id))

    @app.route('/session/<int:session_id>')
    def session_log(session_id):
        session = db.get_or_404(WorkoutSession, session_id)
        all_exercises = Exercise.query.order_by(Exercise.name).all()

        # Group template exercises or session sets by Warmup, Main, Finisher
        sections = ['warmup', 'main', 'finisher']
        section_data = {
            'warmup': {'name': 'Warmup', 'exercises': []},
            'main': {'name': 'Main Workout', 'exercises': []},
            'finisher': {'name': 'Finisher', 'exercises': []}
        }

        # Exercises from template
        template_items = []
        if session.template:
            template_items = sorted(session.template.exercises, key=lambda x: x.order_index)

        # Build list of exercises per section
        # We also support ad-hoc / freestyle exercises added directly to this session's sets
        seen_section_exercises = {s: set() for s in sections}

        for te in template_items:
            sec = te.section if te.section in sections else 'main'
            seen_section_exercises[sec].add(te.exercise_id)
            
            # Fetch previous performance summary
            last_perf = get_last_performance_summary(te.exercise_id, current_session_id=session.id)
            
            # Fetch sets already logged in THIS session for this exercise & section
            current_sets = [s for s in session.sets if s.exercise_id == te.exercise_id and s.section == sec]
            
            section_data[sec]['exercises'].append({
                'exercise': te.exercise,
                'target_sets': te.target_sets,
                'target_reps_or_seconds': te.target_reps_or_seconds,
                'last_perf': last_perf,
                'sets': current_sets,
                'next_set_number': len(current_sets) + 1
            })

        # Check any additional exercises logged in this session not in template
        for st in session.sets:
            sec = st.section if st.section in sections else 'main'
            if st.exercise_id not in seen_section_exercises[sec]:
                seen_section_exercises[sec].add(st.exercise_id)
                last_perf = get_last_performance_summary(st.exercise_id, current_session_id=session.id)
                current_sets = [s for s in session.sets if s.exercise_id == st.exercise_id and s.section == sec]
                
                section_data[sec]['exercises'].append({
                    'exercise': st.exercise,
                    'target_sets': len(current_sets),
                    'target_reps_or_seconds': current_sets[0].reps_or_seconds_done if current_sets else 10,
                    'last_perf': last_perf,
                    'sets': current_sets,
                    'next_set_number': len(current_sets) + 1
                })

        return render_template(
            'log_session.html',
            session=session,
            sections=section_data,
            all_exercises=all_exercises
        )

    @app.route('/session/<int:session_id>/set', methods=['POST'])
    def session_log_set(session_id):
        session = db.get_or_404(WorkoutSession, session_id)
        data = request.get_json(silent=True) or request.form

        exercise_id = int(data.get('exercise_id'))
        section = data.get('section', 'main')
        reps_or_seconds_done = int(data.get('reps_or_seconds_done', 0))
        difficulty_note = data.get('difficulty_note', '').strip()
        rest_seconds = int(data.get('rest_seconds', 60))

        # Auto-compute set number if not provided
        set_number = data.get('set_number')
        if not set_number:
            existing_count = SessionSet.query.filter_by(
                session_id=session.id,
                exercise_id=exercise_id,
                section=section
            ).count()
            set_number = existing_count + 1
        else:
            set_number = int(set_number)

        new_set = SessionSet(
            session_id=session.id,
            exercise_id=exercise_id,
            section=section,
            set_number=set_number,
            reps_or_seconds_done=reps_or_seconds_done,
            difficulty_note=difficulty_note,
            rest_seconds=rest_seconds,
            logged_at=datetime.now()
        )
        db.session.add(new_set)
        db.session.commit()

        # Return JSON for AJAX
        return jsonify({
            'success': True,
            'set': {
                'id': new_set.id,
                'set_number': new_set.set_number,
                'reps_or_seconds_done': new_set.reps_or_seconds_done,
                'difficulty_note': new_set.difficulty_note,
                'rest_seconds': new_set.rest_seconds,
                'logged_at': new_set.logged_at.strftime('%H:%M')
            }
        })

    @app.route('/session/<int:session_id>/set/<int:set_id>/delete', methods=['POST'])
    def session_delete_set(session_id, set_id):
        session = db.get_or_404(WorkoutSession, session_id)
        target_set = SessionSet.query.filter_by(id=set_id, session_id=session.id).first_or_404()
        db.session.delete(target_set)
        db.session.commit()
        return jsonify({'success': True})

    @app.route('/session/<int:session_id>/finish', methods=['POST'])
    def session_finish(session_id):
        session = db.get_or_404(WorkoutSession, session_id)
        notes = request.form.get('notes', '').strip()
        session.notes = notes
        session.completed = True
        session.end_time = datetime.now()
        db.session.commit()

        flash("Great work! Session finished and logged to history.", "success")
        return redirect(url_for('history_detail', session_id=session.id))

    @app.route('/session/<int:session_id>/delete', methods=['POST'])
    def session_delete(session_id):
        session = db.get_or_404(WorkoutSession, session_id)
        db.session.delete(session)
        db.session.commit()
        flash("Workout session deleted.", "info")
        return redirect(url_for('history'))

    # -----------------------------
    # 6. History
    # -----------------------------
    @app.route('/history')
    def history():
        sessions = WorkoutSession.query.order_by(WorkoutSession.date.desc()).all()
        return render_template('history.html', sessions=sessions)

    @app.route('/history/<int:session_id>')
    def history_detail(session_id):
        session = db.get_or_404(WorkoutSession, session_id)
        
        # Group sets by section then exercise
        sections_data = {'warmup': {}, 'main': {}, 'finisher': {}}
        for s in session.sets:
            sec = s.section if s.section in sections_data else 'main'
            if s.exercise.name not in sections_data[sec]:
                sections_data[sec][s.exercise.name] = {
                    'exercise': s.exercise,
                    'sets': []
                }
            sections_data[sec][s.exercise.name]['sets'].append(s)

        duration_mins = None
        if session.end_time and session.date:
            duration_mins = int((session.end_time - session.date).total_seconds() / 60)

        return render_template(
            'history_detail.html',
            session=session,
            sections_data=sections_data,
            duration_mins=duration_mins
        )

    # -----------------------------
    # 7. Progress Charts & Bodyweight
    # -----------------------------
    @app.route('/progress')
    def progress():
        exercises = Exercise.query.order_by(Exercise.name).all()
        recent_bws = BodyweightLog.query.order_by(BodyweightLog.date.desc()).all()
        return render_template('progress.html', exercises=exercises, recent_bws=recent_bws)

    @app.route('/api/progress/exercise/<int:exercise_id>')
    def api_progress_exercise(exercise_id):
        exercise = db.get_or_404(Exercise, exercise_id)
        section = request.args.get('section', 'all')  # all | warmup | main | finisher

        query = SessionSet.query.join(WorkoutSession).filter(
            SessionSet.exercise_id == exercise_id,
            WorkoutSession.completed == True
        )
        if section in ['warmup', 'main', 'finisher']:
            query = query.filter(SessionSet.section == section)

        sets = query.order_by(WorkoutSession.date.asc(), SessionSet.id.asc()).all()

        # Group by session / date to calculate max and total volume
        sessions_map = {}
        for s in sets:
            s_date = s.session.date.strftime("%Y-%m-%d")
            s_key = (s.session_id, s_date)
            if s_key not in sessions_map:
                sessions_map[s_key] = []
            sessions_map[s_key].append(s)

        dates = []
        max_values = []
        avg_values = []
        details = []

        for (s_id, s_date), s_sets in sessions_map.items():
            vals = [s.reps_or_seconds_done for s in s_sets]
            m_val = max(vals)
            a_val = round(sum(vals) / len(vals), 1)
            notes_str = "; ".join([f"Set {s.set_number}: {s.reps_or_seconds_done}{' (' + s.difficulty_note + ')' if s.difficulty_note else ''}" for s in s_sets])
            
            dates.append(s_date)
            max_values.append(m_val)
            avg_values.append(a_val)
            details.append(notes_str)

        unit = "seconds" if exercise.type == "time" else "reps"

        return jsonify({
            'exercise': {
                'id': exercise.id,
                'name': exercise.name,
                'type': exercise.type,
                'unit': unit
            },
            'section': section,
            'dates': dates,
            'max_values': max_values,
            'avg_values': avg_values,
            'details': details
        })

    @app.route('/api/progress/bodyweight')
    def api_progress_bodyweight():
        logs = BodyweightLog.query.order_by(BodyweightLog.date.asc()).all()
        return jsonify({
            'dates': [l.date.strftime("%Y-%m-%d") for l in logs],
            'weights': [l.weight_kg for l in logs],
            'notes': [l.notes or '' for l in logs]
        })

    @app.route('/bodyweight', methods=['POST'])
    def log_bodyweight():
        date_str = request.form.get('date')
        weight_str = request.form.get('weight_kg')
        notes = request.form.get('notes', '').strip()

        if not weight_str:
            flash("Please enter a valid weight.", "danger")
            return redirect(request.referrer or url_for('dashboard'))

        try:
            weight_val = float(weight_str)
        except ValueError:
            flash("Weight must be a numeric value.", "danger")
            return redirect(request.referrer or url_for('dashboard'))

        log_date = date.today()
        if date_str:
            try:
                log_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                pass

        # Check if already logged for this date, upsert
        existing = BodyweightLog.query.filter_by(date=log_date).first()
        if existing:
            existing.weight_kg = weight_val
            existing.notes = notes
            flash(f"Updated bodyweight for {log_date}: {weight_val} kg", "success")
        else:
            new_log = BodyweightLog(date=log_date, weight_kg=weight_val, notes=notes)
            db.session.add(new_log)
            flash(f"Logged bodyweight for {log_date}: {weight_val} kg", "success")

        db.session.commit()
        return redirect(request.referrer or url_for('dashboard'))

    @app.route('/bodyweight/<int:log_id>/delete', methods=['POST'])
    def delete_bodyweight(log_id):
        log = db.get_or_404(BodyweightLog, log_id)
        db.session.delete(log)
        db.session.commit()
        flash("Bodyweight entry removed.", "info")
        return redirect(request.referrer or url_for('progress'))

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
