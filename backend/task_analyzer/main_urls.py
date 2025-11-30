from django.urls import path, include
from django.http import JsonResponse

def api_root(request):
    """API root endpoint with documentation."""
    return JsonResponse({
        'message': 'Smart Task Analyzer API',
        'version': '1.0',
        'endpoints': {
            'analyze_tasks': {
                'method': 'POST',
                'path': '/api/tasks/analyze/',
                'description': 'Score and analyze tasks by priority'
            },
            'suggest_tasks': {
                'method': 'GET',
                'path': '/api/tasks/suggest/',
                'description': 'Get top task suggestions for today'
            },
            'list_tasks': {
                'method': 'GET',
                'path': '/api/tasks/',
                'description': 'List all tasks in database'
            },
            'create_task': {
                'method': 'POST',
                'path': '/api/tasks/create/',
                'description': 'Create a new task'
            }
        }
    })

urlpatterns = [
    path('api/', api_root, name='api-root'),
    path('api/tasks/', include('tasks.urls')),
]
