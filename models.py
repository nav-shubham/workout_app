from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Exercise(db.Model):
    __tablename__ = 'exercises'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    type = db.Column(db.String(20), nullable=False)  # reps | time | weighted
    muscle_group = db.Column(db.String(50), nullable=True)  # Chest, Back, Legs, Shoulders, Arms, Core, Full Body
    notes = db.Column(db.Text, nullable=True)

    template_exercises = db.relationship('TemplateExercise', back_populates='exercise', cascade='all, delete-orphan')
    session_sets = db.relationship('SessionSet', back_populates='exercise', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'muscle_group': self.muscle_group,
            'notes': self.notes or ''
        }


class WorkoutTemplate(db.Model):
    __tablename__ = 'workout_templates'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    notes = db.Column(db.Text, nullable=True)

    exercises = db.relationship('TemplateExercise', back_populates='template', order_by='TemplateExercise.order_index', cascade='all, delete-orphan')
    sessions = db.relationship('WorkoutSession', back_populates='template')

    def exercises_by_section(self):
        sections = {'warmup': [], 'main': [], 'finisher': []}
        for item in sorted(self.exercises, key=lambda x: x.order_index):
            if item.section in sections:
                sections[item.section].append(item)
            else:
                sections['main'].append(item)
        return sections


class TemplateExercise(db.Model):
    __tablename__ = 'template_exercises'

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('workout_templates.id', ondelete='CASCADE'), nullable=False)
    exercise_id = db.Column(db.Integer, db.ForeignKey('exercises.id', ondelete='CASCADE'), nullable=False)
    section = db.Column(db.String(20), nullable=False)  # warmup | main | finisher
    target_sets = db.Column(db.Integer, default=3, nullable=False)
    target_reps_or_seconds = db.Column(db.Integer, default=10, nullable=False)
    order_index = db.Column(db.Integer, default=0, nullable=False)

    template = db.relationship('WorkoutTemplate', back_populates='exercises')
    exercise = db.relationship('Exercise', back_populates='template_exercises')


class WeekPlan(db.Model):
    __tablename__ = 'week_plans'

    id = db.Column(db.Integer, primary_key=True)
    day_of_week = db.Column(db.Integer, unique=True, nullable=False)  # 0: Mon, 1: Tue, ..., 6: Sun
    template_id = db.Column(db.Integer, db.ForeignKey('workout_templates.id', ondelete='SET NULL'), nullable=True)

    template = db.relationship('WorkoutTemplate')


class WorkoutSession(db.Model):
    __tablename__ = 'workout_sessions'

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('workout_templates.id', ondelete='SET NULL'), nullable=True)
    date = db.Column(db.DateTime, default=datetime.now, nullable=False)
    end_time = db.Column(db.DateTime, nullable=True)
    completed = db.Column(db.Boolean, default=False, nullable=False)
    notes = db.Column(db.Text, nullable=True)

    template = db.relationship('WorkoutTemplate', back_populates='sessions')
    sets = db.relationship('SessionSet', back_populates='session', order_by='SessionSet.id', cascade='all, delete-orphan')


class SessionSet(db.Model):
    __tablename__ = 'session_sets'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('workout_sessions.id', ondelete='CASCADE'), nullable=False)
    exercise_id = db.Column(db.Integer, db.ForeignKey('exercises.id', ondelete='CASCADE'), nullable=False)
    section = db.Column(db.String(20), nullable=False)  # warmup | main | finisher
    set_number = db.Column(db.Integer, nullable=False)
    reps_or_seconds_done = db.Column(db.Integer, nullable=False)
    difficulty_note = db.Column(db.String(100), nullable=True)  # band color, assist, extra weight, tempo, etc.
    rest_seconds = db.Column(db.Integer, default=60, nullable=True)
    logged_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    session = db.relationship('WorkoutSession', back_populates='sets')
    exercise = db.relationship('Exercise', back_populates='session_sets')


class BodyweightLog(db.Model):
    __tablename__ = 'bodyweight_logs'

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, default=date.today, nullable=False)
    weight_kg = db.Column(db.Float, nullable=False)
    notes = db.Column(db.String(200), nullable=True)
