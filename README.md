# BarCraft — Calisthenics Workout Tracker

A personal, single-user calisthenics workout tracker web application built with **Flask**, **SQLAlchemy**, **SQLite**, and **Chart.js**, structured around a standing weekly split of **Warmup**, **Main**, and **Finisher** routines.

---

## 🌟 Key Features

1. **Structured Workout Templates**
   - Workouts are organized into three fixed, collapsible phases:
     - **Warmup:** Joint preparation, dynamic stretching, light activation.
     - **Main:** Primary compound strength progressions (pull-ups, dips, rows, handstands).
     - **Finisher:** Core burnout, grip training, and high-rep sets.
   - Drag/reorder movements and customize target sets and reps/hold times.

2. **Standing Week Plan (Mon–Sun)**
   - 7-day schedule grid mapping each day to a template or **Rest**.
   - Standing split persists week-to-week without needing to re-plan every Monday.

3. **High-Efficiency Live Workout Logger (Mobile-Optimized)**
   - **AJAX-Powered:** Log sets instantly with no page reloads.
   - **Progression Prompts:** Automatically displays *"Last time you did X reps"* right beside the input field—the single highest-value feature for progressive overload.
   - **Rest Timer:** Automatic countdown timer with audio sound beep and vibration ping upon expiry, plus +15s / +30s / Skip controls.
   - **Large Tap Targets:** Stepper `+` and `-` buttons designed for gym phone use.

4. **Progress & Analytics**
   - **Movement Progression Line Charts (Chart.js):** Max reps or hold times over time.
   - **Section Filter:** Filter by *Main Workout Only*, *Warmup Only*, or *Finisher Only* so warmup sets don't muddy your peak performance trend line.
   - **Bodyweight Tracking:** Log weight with date and contextual notes; visualizes bodyweight history and delta against past entries.
   - **Streak & Consistency:** Tracks active workout streaks and completed sessions.

---

## 🛠️ Tech Stack & Setup

- **Python 3.12+ / 3.13**
- **Environment Management:** `uv`
- **Backend:** Flask, Flask-SQLAlchemy, SQLite
- **Frontend:** Jinja2, Bootstrap 5.3 (Dark Athletic Theme), Chart.js
- **Audio:** Web Audio API (zero external sound dependencies)

### Quick Start with `uv`

1. **Clone or navigate to project directory:**
   ```bash
   cd D:\PythonTools\workout_app
   ```

2. **Create virtual environment and install dependencies using `uv`:**
   ```bash
   uv venv .venv
   uv pip install -r requirements.txt --python .venv\Scripts\python.exe
   ```

3. **Run the Flask application:**
   ```bash
   uv run python app.py
   ```
   Or using standard flask CLI:
   ```bash
   .venv\Scripts\flask run
   ```

4. **Open in browser:**
   ```
   http://127.0.0.1:5000
   ```

---

## 📂 Project Structure

```
workout_app/
├── app.py                 # Flask app factory, business logic, routes & APIs
├── models.py              # SQLAlchemy database models
├── seed_data.py           # Pre-populated calisthenics exercises & default splits
├── test_app.py            # Automated test suite
├── database.db            # SQLite database file (gitignored)
├── requirements.txt       # Project dependencies
├── templates/
│   ├── base.html          # Base layout, navbar, audio rest timer overlay
│   ├── dashboard.html     # Today's plan, streak, bodyweight widget
│   ├── library.html       # Exercise CRUD & filterable catalog
│   ├── templates_list.html# Workout templates cards
│   ├── templates_builder.html # 3-section routine builder
│   ├── week_plan.html     # 7-day standing schedule
│   ├── log_session.html   # Active live workout logging screen
│   ├── history.html       # Past session list
│   ├── history_detail.html# Deep session breakdown
│   └── progress.html      # Chart.js progression & bodyweight charts
└── static/
    ├── css/style.css      # Dark athletic theme, mobile touch targets
    └── js/timer.js        # Rest timer, web audio synthesizer, steppers
```

---

## 🧪 Running Tests

Run the test suite with `uv`:
```bash
uv run python test_app.py
```
