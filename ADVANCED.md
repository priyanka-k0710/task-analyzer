# Advanced Smart Task Analyzer

This portfolio extension preserves Priyanka's original Django REST Framework task-scoring engine and its four strategies. The new daily planner and dashboard were prepared with AI assistance; the [original implementation](https://github.com/priyanka-k0710/task-analyzer/tree/716fcb0af6f3280463390e3312d0259f2559edea) is preserved in the Git history, and its scoring formulas are reused unchanged.

**[Live demo](https://smart-task-analyzer-demo.onrender.com/)**.

## What's new

- **Dependency-aware daily plan:** Set 0.25–24 available work hours. The server repeatedly selects the highest-scored task whose prerequisites have already been scheduled and whose full estimate fits in the remaining budget. Ties are broken by earlier deadline and then task ID. Tasks are never started before their prerequisites.
- **Actionable warnings:** Detect every circular dependency (including self-loops), absent prerequisite IDs and their descendants. Keep blocked tasks separate from capacity-deferred tasks, and flag unscheduled work that is due today or overdue.
- **Execution dashboard:** See planned vs available hours, task counts, overdue and due-today signals, a numbered time-offset schedule, reasons for deferred work, and prerequisite links. Use the original priority analysis for the underlying ranking.
- **CSV export:** Download the scheduled and unscheduled tasks with estimates, priorities, dependencies, execution offsets, and reasons. User text is escaped to guard against spreadsheet formula execution.

## Reviewer flow

Click **Try sample day**. This loads the five existing fictional tasks and builds a plan for eight hours. Change available hours or scoring strategy and select **Build daily plan** to compare feasible schedules. Open dependency insights to see prerequisite links; use **Export CSV** for a local copy.

The app is stateless: it processes the supplied tasks in the actual Django backend without retaining task contents. It is not an LLM or AI-generated planner; it uses deterministic scoring, strongly connected components, and greedy scheduling. It does not guarantee an optimal schedule, schedule partial tasks, manage completion history, account for meetings, or make calendar appointments. If a prerequisite was completed earlier, omit that dependency before planning.

## API

`POST /api/tasks/plan/` accepts `tasks`, `work_hours` and `strategy` (same task and strategy fields as the original analyzer). Returns `scheduled`, `unscheduled`, `insights`, dependency edges, and capacity totals. All dates are compared using the backend's current day. The app accepts up to 100 tasks per request. The original `POST /api/tasks/analyze/` remains available.

## Verify

```sh
pip install -r backend/requirements-demo.txt pytest
cd backend
python -m pytest -q test_scoring.py test_demo.py test_planner.py
python manage.py runserver 8000 --settings=demo_settings
```

Visit http://127.0.0.1:8000/. Docker and Render configuration remain compatible with the existing one-service deployment. The public app is deployed from `mirai-demo`; `main` contains the same application and updated documentation.
