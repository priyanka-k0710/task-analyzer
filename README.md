# 🚀 Smart Task Analyzer

> **Advanced portfolio version:** The original priority analyzer now has a dependency-aware daily work planner, capacity insights, warnings, and CSV export. See [ADVANCED.md](ADVANCED.md) for the reviewer flow, methodology, and AI-assisted enhancement disclosure. See [DEMO.md](DEMO.md) for one-service deployment. [Original assignment before enhancements](https://github.com/priyanka-k0710/task-analyzer/tree/716fcb0af6f3280463390e3312d0259f2559edea) is preserved in the Git history.


**Intelligently score and prioritize tasks based on urgency, importance, effort, and dependencies.**

**[Live demo](https://smart-task-analyzer-demo.onrender.com/)** · Click **Try sample day**, then change available hours and build a daily plan. The free-hosted app may take about a minute to wake after inactivity.

A full-stack web application (Django REST backend + HTML/CSS/JavaScript frontend) that helps you decide which task to work on first using a multi-factor priority-scoring algorithm.

## ✨ Features
- 🤖 **Multi-factor priority scoring**: considers urgency, importance, effort, and dependencies
- 🎯 **4 strategies**: Smart Balance, Fastest Wins, High Impact, Deadline Driven
- 🔗 **Circular dependency detection**: prevents impossible task chains
- ✅ **Validation** of task data at every step
- 📊 **Visual priority badges**: Critical, High, Medium, Low
- 🎨 **Responsive UI** that works on desktop, tablet, and mobile
- 📋 **Interactive task management**: add, edit, delete, and analyze tasks
- **Daily planner**: schedule prerequisite-safe work within available hours
- **Capacity and dependency insights**: flag blockers, circular dependencies, deadline risk and deferred work
- **CSV export**: download the plan and unscheduled tasks

## 🧰 Tech Stack
| Layer | Technology |
|---|---|
| Backend | Python, Django 4.2, Django REST Framework |
| Frontend | HTML, CSS, JavaScript |
| Testing | pytest (45 verified tests) |

## 🚀 Quick Start

**Prerequisites:** Python 3.12+, pip and a modern web browser.

From the repository root:

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements-demo.txt
cd backend
python manage.py runserver 8000 --settings=demo_settings
```

Open **http://localhost:8000/**. The portfolio app runs its UI and API on the same origin; no persistent database or separate frontend server is required. See [DEMO.md](DEMO.md) for Docker and deployment instructions.

## 📁 Project Structure
```
task-analyzer/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── settings.py
│   ├── models.py
│   ├── views.py
│   ├── serializers.py
│   ├── urls.py
│   ├── scoring.py          # core scoring algorithm
│   ├── test_scoring.py     # unit tests
│   └── task_analyzer/
│       └── urls.py
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── script.js
├── README.md
├── SUBMISSION.md
└── .gitignore
```

## 🧠 How the Scoring Works
Each task is scored using four factors:

**1. Urgency** (0.5 to 3.0+)
- Past due: `3.0 + (days_late × 0.5)`
- Due today: `3.0`
- Due tomorrow: `2.8`
- Far in the future: `0.5`

**2. Effort bonus** (0 to 30 points), where quick tasks get more
- ≤ 0.5 hours: 30 · ≤ 1 hour: 25 · ≤ 2 hours: 20 · ≤ 4 hours: 10 · more than 4 hours: 0

**3. Dependency boost** (0 to 50 points)
- +15 points for each task that this task blocks (capped at 50)

**4. Importance** (1 to 10), provided by the user

**Strategies**
| Strategy | Formula |
|---|---|
| Smart Balance (default) | `(urgency × importance × 10) + effort_bonus + dependency_boost` |
| Fastest Wins | `(effort_bonus × 2) + (urgency × importance)` |
| High Impact | `(importance × 10) + urgency + effort_bonus` |
| Deadline Driven | `(urgency × importance × 15) + effort_bonus` |

## 📡 API
Base URL: `http://localhost:8000/api`

| Method | Endpoint | Description |
|---|---|---|
| POST | `/tasks/analyze/` | Score and sort a list of tasks |
| POST | `/tasks/plan/` | Build a dependency-aware plan within available work hours |

The stateless portfolio demo also exposes `GET /health/` at the service root. See [ADVANCED.md](ADVANCED.md) for the daily planner request and response format.

**Example: `POST /tasks/analyze/`**

Request:
```json
{
  "tasks": [
    {
      "id": 1,
      "title": "Fix login bug",
      "due_date": "2025-12-01",
      "estimated_hours": 2,
      "importance": 9,
      "dependencies": []
    }
  ],
  "strategy": "smart_balance"
}
```

Response:
```json
{
  "scored_tasks": [
    {
      "id": 1,
      "title": "Fix login bug",
      "priority_score": 290,
      "explanation": "Due today - High importance - Quick win (2h)",
      "due_date": "2025-12-01",
      "estimated_hours": 2,
      "importance": 9,
      "dependencies": []
    }
  ],
  "count": 1,
  "strategy": "smart_balance",
  "errors": []
}
```

## 🧪 Testing
```bash
cd backend
python -m pytest -q test_scoring.py test_demo.py test_planner.py
```
Covers scoring, four strategies, dependency and circular-dependency detection, task validation, scheduling, capacity and blocker warnings.

## 🏗️ Design Decisions
- **Multi-factor scoring** gives better decisions than sorting by due date alone
- **Escalating urgency**: the later a task is past due, the higher its urgency
- **Effort bonus** favours quick wins to build momentum
- **Strategy pattern** lets users switch prioritization approaches
- **REST API** keeps the frontend and backend separate

## 🐛 Troubleshooting
| Issue | Solution |
|---|---|
| Port 8000 already in use | `python manage.py runserver 8001 --settings=demo_settings` |
| Module not found | Activate your virtual environment, then `pip install -r backend/requirements-demo.txt` (from repository root) |
| Frontend won't load data | Open the app through the Django server at `localhost:8000` |
| Tests fail | Install `pytest` and the demo requirements; run the listed tests from `backend`. |

## 👩‍💻 Author
**Priyanka Kaushal**: MCA, Thapar Institute of Engineering & Technology
📫 priyanka.k260710@gmail.com

Built as part of the Singularium internship assignment (December 2025).
