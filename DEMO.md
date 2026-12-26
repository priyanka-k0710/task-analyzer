# Review-ready portfolio demo

This version packages the original Smart Task Analyzer frontend and Django REST Framework scoring endpoint as one web service, so the reviewer does not need a backend running on their own machine. The underlying scoring algorithm and original design remain the same.

**[Live demo](https://smart-task-analyzer-demo.onrender.com/)**.

## Try it

1. Click **Try sample day** to load five fictional tasks and generate an eight-hour plan.
2. Change the available work hours and select **Build daily plan** to compare feasible schedules.
3. Review deadline risks, blockers, dependencies and the original priority analysis.
4. Export the plan as CSV if desired.

The hosted portfolio version is deliberately stateless. Task entry and deletion happen in the browser; scoring is processed by the actual Django backend. The demo neither persists nor exposes a shared task database. Don't include private task information. The [original implementation](https://github.com/priyanka-k0710/task-analyzer/tree/716fcb0af6f3280463390e3312d0259f2559edea) is preserved in the Git history; the advanced version is now the main project.

## Local demo

With Python 3.12 or newer, from the repository root:

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements-demo.txt
cd backend
python manage.py runserver 8000 --settings=demo_settings
```

Visit http://127.0.0.1:8000/ — one process serves both UI and API.

## Docker or Render

Build and run:

```sh
docker build -t smart-task-analyzer-demo .
docker run --rm -p 8000:8000 smart-task-analyzer-demo
```

Render Blueprint: create a Blueprint from this repository, select branch `main` for a new deployment, and use the root `render.yaml`. It specifies a free Docker web service, no persistent database, generated Django secret, and `/health/` as its health-check path. No paid plan or database is needed. The free instance can spin down when idle; the first request may take time to start.

## Verification

```sh
pip install pytest
cd backend
python -m pytest -q test_scoring.py test_demo.py test_planner.py
```

Deployment preparation fixes: use a same-origin API path, align the existing API view with the scoring engine's actual signature, validate bounded task input, correct the dependency explanation label (without changing its scoring formula), and add a stateless demo server and deployment settings.

Original application and scoring logic: Priyanka Kaushal. Demo deployment and compatibility adjustments: AI-assisted preparation.
