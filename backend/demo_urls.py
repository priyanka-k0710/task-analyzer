"""Serve the original frontend and its analysis API from one origin."""
from pathlib import Path
from django.http import FileResponse, JsonResponse
from django.urls import path
from views import TaskAnalyzeView
from plan_views import DailyPlanView

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
ASSETS = {"index.html": "text/html; charset=utf-8", "script.js": "application/javascript", "styles.css": "text/css"}

def asset(request, filename):
    response = FileResponse((FRONTEND / filename).open("rb"), content_type=ASSETS[filename])
    response["X-Robots-Tag"] = "noindex, nofollow"
    response["Cache-Control"] = "no-cache"
    return response

def health(request):
    return JsonResponse({"status": "ok"})

urlpatterns = [
    path("", asset, {"filename": "index.html"}),
    path("index.html", asset, {"filename": "index.html"}),
    path("styles.css", asset, {"filename": "styles.css"}),
    path("script.js", asset, {"filename": "script.js"}),
    path("health/", health),
    path("api/tasks/analyze/", TaskAnalyzeView.as_view()),
    path("api/tasks/plan/", DailyPlanView.as_view()),
]
