import unittest
import json
from datetime import date, datetime
from app import create_app
from models import db, Exercise, WorkoutTemplate, TemplateExercise, WeekPlan, WorkoutSession, SessionSet, BodyweightLog

class WorkoutAppTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()
            from seed_data import seed_database
            seed_database()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_seed_data_loaded(self):
        with self.app.app_context():
            # Should have at least 20 seeded exercises
            self.assertGreaterEqual(Exercise.query.count(), 20)
            # Should have 2 seeded templates
            self.assertGreaterEqual(WorkoutTemplate.query.count(), 2)
            # Should have 7 week plan days
            self.assertEqual(WeekPlan.query.count(), 7)

    def test_dashboard_route(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Streak', res.data)
        self.assertIn(b'Workouts', res.data)

    def test_exercise_library_crud(self):
        # 1. Add exercise
        res = self.client.post('/library', data={
            'name': 'Pseudo Planche Push-ups',
            'type': 'reps',
            'muscle_group': 'Chest',
            'notes': 'Forward lean with hands at hips'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Pseudo Planche Push-ups', res.data)

        # 2. Edit exercise
        with self.app.app_context():
            ex = Exercise.query.filter_by(name='Pseudo Planche Push-ups').first()
            ex_id = ex.id
        
        res = self.client.post(f'/library/{ex_id}/edit', data={
            'name': 'Pseudo Planche Push-ups (Lean)',
            'type': 'reps',
            'muscle_group': 'Shoulders',
            'notes': 'Deep lean'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Pseudo Planche Push-ups (Lean)', res.data)

        # 3. Delete exercise
        res = self.client.post(f'/library/{ex_id}/delete', follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Exercise, ex_id))

    def test_template_builder_and_save(self):
        with self.app.app_context():
            pu = Exercise.query.filter_by(name='Pull-ups').first()
            dp = Exercise.query.filter_by(name='Dips').first()
            pl = Exercise.query.filter_by(name='Plank').first()
            pu_id, dp_id, pl_id = pu.id, dp.id, pl.id

        # Create new template via JSON save endpoint
        payload = {
            'name': 'Upper Body Blast',
            'notes': 'High volume pull & dip work',
            'exercises': [
                {'exercise_id': pu_id, 'section': 'warmup', 'target_sets': 2, 'target_reps_or_seconds': 5, 'order_index': 0},
                {'exercise_id': dp_id, 'section': 'main', 'target_sets': 4, 'target_reps_or_seconds': 12, 'order_index': 0},
                {'exercise_id': pl_id, 'section': 'finisher', 'target_sets': 3, 'target_reps_or_seconds': 60, 'order_index': 0}
            ]
        }
        res = self.client.post('/templates/save', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        template_id = data['template_id']

        with self.app.app_context():
            t = db.session.get(WorkoutTemplate, template_id)
            self.assertEqual(t.name, 'Upper Body Blast')
            sections = t.exercises_by_section()
            self.assertEqual(len(sections['warmup']), 1)
            self.assertEqual(len(sections['main']), 1)
            self.assertEqual(len(sections['finisher']), 1)
            self.assertEqual(sections['warmup'][0].exercise.name, 'Pull-ups')

    def test_week_plan_update(self):
        with self.app.app_context():
            t1 = WorkoutTemplate.query.first()
            t1_id = str(t1.id)

        form_data = {
            'day_0': t1_id,
            'day_1': '',
            'day_2': t1_id,
            'day_3': '',
            'day_4': t1_id,
            'day_5': '',
            'day_6': ''
        }
        res = self.client.post('/week-plan', data=form_data, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        with self.app.app_context():
            wp0 = WeekPlan.query.filter_by(day_of_week=0).first()
            wp1 = WeekPlan.query.filter_by(day_of_week=1).first()
            self.assertEqual(wp0.template_id, int(t1_id))
            self.assertIsNone(wp1.template_id)

    def test_workout_logging_flow(self):
        # 1. Start new session with template Full Body A
        with self.app.app_context():
            template_a = WorkoutTemplate.query.filter(WorkoutTemplate.name.like('%Full Body A%')).first()
            template_a_id = template_a.id
            pu = Exercise.query.filter_by(name='Pull-ups').first()
            pu_id = pu.id

        res = self.client.get(f'/session/new?template_id={template_a_id}', follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        with self.app.app_context():
            session = WorkoutSession.query.order_by(WorkoutSession.id.desc()).first()
            session_id = session.id

        # 2. Log Set 1 via AJAX POST
        set_payload = {
            'exercise_id': pu_id,
            'section': 'main',
            'set_number': 1,
            'reps_or_seconds_done': 10,
            'difficulty_note': '+5kg',
            'rest_seconds': 90
        }
        res = self.client.post(f'/session/{session_id}/set', data=json.dumps(set_payload), content_type='application/json')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['set']['set_number'], 1)
        self.assertEqual(data['set']['reps_or_seconds_done'], 10)
        self.assertEqual(data['set']['difficulty_note'], '+5kg')
        set_id = data['set']['id']

        # 3. Log Set 2
        set_payload_2 = {
            'exercise_id': pu_id,
            'section': 'main',
            'set_number': 2,
            'reps_or_seconds_done': 8,
            'difficulty_note': '+5kg',
            'rest_seconds': 90
        }
        res2 = self.client.post(f'/session/{session_id}/set', data=json.dumps(set_payload_2), content_type='application/json')
        self.assertEqual(res2.status_code, 200)

        # 4. Finish session
        res_finish = self.client.post(f'/session/{session_id}/finish', data={'notes': 'Felt strong!'}, follow_redirects=True)
        self.assertEqual(res_finish.status_code, 200)

        with self.app.app_context():
            updated_session = db.session.get(WorkoutSession, session_id)
            self.assertTrue(updated_session.completed)
            self.assertEqual(updated_session.notes, 'Felt strong!')
            self.assertEqual(len(updated_session.sets), 2)

        # 5. Verify Progression Prompt on next session starting from same template
        res_new_session = self.client.get(f'/session/new?template_id={template_a_id}', follow_redirects=True)
        self.assertEqual(res_new_session.status_code, 200)
        # Should surface "Last time: 10 (+5kg), 8 (+5kg)"
        self.assertIn(b'Last time:', res_new_session.data)

        # 6. Verify Progress API
        res_progress = self.client.get(f'/api/progress/exercise/{pu_id}?section=main')
        self.assertEqual(res_progress.status_code, 200)
        prog_data = res_progress.get_json()
        self.assertEqual(prog_data['exercise']['name'], 'Pull-ups')
        self.assertEqual(len(prog_data['dates']), 1)
        self.assertEqual(prog_data['max_values'][0], 10)

    def test_bodyweight_logging(self):
        res = self.client.post('/bodyweight', data={
            'date': '2026-09-08',
            'weight_kg': '74.2',
            'notes': 'Morning fasted'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)

        with self.app.app_context():
            log = BodyweightLog.query.filter_by(weight_kg=74.2).first()
            self.assertIsNotNone(log)
            self.assertEqual(log.notes, 'Morning fasted')

        # Test Bodyweight API
        res_api = self.client.get('/api/progress/bodyweight')
        self.assertEqual(res_api.status_code, 200)
        data = res_api.get_json()
        self.assertIn(74.2, data['weights'])


if __name__ == '__main__':
    unittest.main()
