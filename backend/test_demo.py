"""Smoke tests for the stateless portfolio demo entry points."""
import os
from datetime import date, timedelta

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "demo_settings")
import django
django.setup()
from django.test import Client


def tasks():
    today = date.today()
    return [
        {"id": 1, "title": "Fix login bug", "due_date": str(today),
         "estimated_hours": 2, "importance": 9, "dependencies": []},
        {"id": 2, "title": "Design dashboard", "due_date": str(today + timedelta(days=1)),
         "estimated_hours": 4, "importance": 8, "dependencies": [1]},
    ]


def test_same_origin_assets_and_health():
    client = Client()
    for path in ["/", "/styles.css", "/script.js", "/health/"]:
        assert client.get(path).status_code == 200
    response = client.get("/script.js")
    assert b"const API_BASE_URL = '/api';" in b"".join(response.streaming_content)
    assert client.get("/api/tasks/").status_code == 404


def test_analysis_through_actual_django_endpoint():
    client = Client()
    for strategy in ["smart_balance", "fastest_wins", "high_impact", "deadline_driven"]:
        response = client.post("/api/tasks/analyze/", {"tasks": tasks(), "strategy": strategy},
                               content_type="application/json")
        assert response.status_code == 200
        result = response.json()
        assert result["strategy"] == strategy and result["count"] == 2
        assert result["scored_tasks"][0]["id"] == 1
        assert result["scored_tasks"][0]["priority_score"] >= result["scored_tasks"][1]["priority_score"]


def test_circular_dependency_warning():
    client = Client()
    items = tasks()
    items[0]["dependencies"] = [2]
    response = client.post("/api/tasks/analyze/", {"tasks": items}, content_type="application/json")
    assert response.status_code == 200
    assert any(error["type"] == "circular_dependency" for error in response.json()["errors"])


def test_bad_strategy_and_duplicate_ids():
    client = Client()
    assert client.post("/api/tasks/analyze/", {"tasks": tasks(), "strategy": "invalid"},
                       content_type="application/json").status_code == 400
    assert client.post("/api/tasks/analyze/", {"tasks": [tasks()[0], tasks()[0]]},
                       content_type="application/json").status_code == 400
