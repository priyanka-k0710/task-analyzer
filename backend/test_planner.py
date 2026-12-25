from datetime import date, timedelta
import os
import pytest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "demo_settings")
import django
django.setup()
from django.test import Client
from planner import make_daily_plan


def task(tid, hours=1, importance=5, deps=None, due_offset=0):
    return {"id": tid, "title": f"Task {tid}", "due_date": str(date.today()+timedelta(days=due_offset)),
            "estimated_hours": hours, "importance": importance, "dependencies": deps or []}


def plan(tasks, hours=8, strategy="smart_balance"):
    return make_daily_plan({"tasks": tasks, "work_hours": hours, "strategy": strategy})


def test_prerequisite_order_even_when_dependent_has_higher_score():
    result = plan([task(2, importance=10, deps=[1]), task(1, importance=1)], 2)
    assert [row["id"] for row in result["scheduled"]] == [1, 2]
    assert result["planned_hours"] == 2
    assert result["remaining_hours"] == 0


def test_fit_budget_while_deferring_high_priority_oversize():
    result = plan([task(1, hours=6, importance=10), task(2, hours=2), task(3, hours=1, deps=[1])], 3)
    assert [row["id"] for row in result["scheduled"]] == [2]
    assert result["remaining_hours"] == 1
    assert len(result["unscheduled"]) == 2
    assert all(row["status"] == "deferred" for row in result["unscheduled"])
    assert result["insights"]["deadline_risk"] == 2


def test_detect_all_cycles_missing_and_transitive_blockers():
    result = plan([task(1, deps=[2]), task(2, deps=[1]), task(3, deps=[3]), task(4, deps=[1]),
                   task(5, deps=[99]), task(6, deps=[5]), task(7)])
    assert [row["id"] for row in result["scheduled"]] == [7]
    assert result["insights"]["blocked"] == 6
    unscheduled = {row["id"]: row for row in result["unscheduled"]}
    assert "Circular dependency" in unscheduled[1]["reasons"][0]
    assert "Circular dependency" in unscheduled[3]["reasons"][0]
    assert "#99" in unscheduled[5]["reasons"][0]
    assert "#5" in unscheduled[6]["reasons"][0]


def test_zero_duration_and_fractional_budget():
    result = plan([task(1, .1), task(2, .2), task(3, 0, deps=[1, 2])], .3)
    assert len(result["scheduled"]) == 3
    assert abs(result["planned_hours"] - .3) < 1e-8


def test_deterministic_ties_and_deadline_metrics():
    result = plan([task(4), task(2), task(8, due_offset=-1)], 1)
    assert [row["id"] for row in result["scheduled"]] == [8]
    assert result["insights"]["overdue"] == 1
    assert result["insights"]["deadline_risk"] == 2
    assert [row["id"] for row in result["unscheduled"]] == [2, 4]


@pytest.mark.parametrize("payload", [
    {}, {"tasks": [task(1)], "work_hours": 0},
    {"tasks": [task(1)], "work_hours": 25},
    {"tasks": [task(1), task(1)]},
    {"tasks": [{**task(1), "estimated_hours": "3"}]},
    {"tasks": [{**task(1), "dependencies": [None]}]},
    {"tasks": [{**task(1), "due_date": "2025-02-30"}]},
    {"tasks": [task(1)], "strategy": "unknown"},
])
def test_validation(payload):
    with pytest.raises(ValueError):
        make_daily_plan(payload)


def test_actual_endpoint():
    client = Client()
    response = client.post("/api/tasks/plan/", {"tasks": [task(2, deps=[1]), task(1)], "work_hours": 2},
                           content_type="application/json")
    assert response.status_code == 200
    assert [row["id"] for row in response.json()["scheduled"]] == [1, 2]
    assert client.post("/api/tasks/plan/", {"tasks":[]}, content_type="application/json").status_code == 400
