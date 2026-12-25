"""
Django REST API views for task analysis.

Views handle:
- API endpoint logic
- Request/response handling
- Business logic orchestration
- Error handling and validation
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from models import Task
from scoring import TaskScoringEngine
from serializers import ScoredTaskSerializer
import json


class TaskAnalyzeView(APIView):
    """
    API endpoint for analyzing and scoring tasks.
    
    POST /api/tasks/analyze/
    Accept a list of tasks and return them sorted by priority score.
    
    Request format:
    {
        "tasks": [
            {
                "id": 1,
                "title": "Fix login bug",
                "due_date": "2025-11-30",
                "estimated_hours": 3,
                "importance": 8,
                "dependencies": []
            }
        ],
        "strategy": "smart_balance"  # optional, defaults to smart_balance
    }
    """

    def post(self, request):
        """
        Score and analyze tasks.
        
        Args:
            request: HTTP request with tasks and strategy
            
        Returns:
            JSON response with scored tasks and any errors
        """
        try:
            data = request.data

            if not isinstance(data, dict):
                return Response(
                    {'error': 'Request body must be a JSON object'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            tasks = data.get('tasks', [])
            strategy = data.get('strategy', 'smart_balance')

            if not isinstance(tasks, list):
                return Response(
                    {'error': 'Tasks must be a list'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if len(tasks) == 0:
                return Response(
                    {'error': 'At least one task is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Bound and validate public demo requests before scoring.
            if strategy not in ('smart_balance', 'fastest_wins', 'high_impact', 'deadline_driven'):
                return Response({'error': 'Unknown strategy'}, status=status.HTTP_400_BAD_REQUEST)
            if len(tasks) > 100:
                return Response({'error': 'Maximum 100 tasks'}, status=status.HTTP_400_BAD_REQUEST)
            if any(not isinstance(task, dict) or type(task.get('id')) is not int for task in tasks):
                return Response({'error': 'Each task must have an integer id'}, status=status.HTTP_400_BAD_REQUEST)
            if len({task['id'] for task in tasks}) != len(tasks):
                return Response({'error': 'Task IDs must be unique'}, status=status.HTTP_400_BAD_REQUEST)

            # Initialize scoring engine
            try:
                engine = TaskScoringEngine(strategy=strategy)
            except ValueError as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Score tasks
            scored_tasks, errors = engine.score_tasks(tasks)

            # Add explanations
            for task in scored_tasks:
                task['explanation'] = engine.get_explanation(
                    task, task['priority_score']
                )

            response_data = {
                'scored_tasks': scored_tasks,
                'count': len(scored_tasks),
                'strategy': strategy
            }

            if errors:
                response_data['errors'] = errors
                response_data['error_count'] = len(errors)

            return Response(response_data, status=status.HTTP_200_OK)

        except json.JSONDecodeError:
            return Response(
                {'error': 'Invalid JSON format'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Server error: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TaskSuggestView(APIView):
    """
    API endpoint for getting top task suggestions for today.
    
    GET /api/tasks/suggest/?strategy=smart_balance
    Return the top 3 tasks the user should work on today.
    
    Query parameters:
    - strategy: One of 'fastest_wins', 'high_impact', 'deadline_driven', 'smart_balance'
    - limit: Number of suggestions (default 3, max 10)
    """

    def get(self, request):
        """
        Get top task suggestions.
        
        Args:
            request: HTTP request with optional strategy and limit parameters
            
        Returns:
            JSON response with top 3 task suggestions and explanations
        """
        try:
            # Get all tasks from database
            all_tasks = Task.objects.all()

            if not all_tasks.exists():
                return Response(
                    {
                        'message': 'No tasks available',
                        'suggestions': [],
                        'count': 0
                    },
                    status=status.HTTP_200_OK
                )

            # Convert to dict format
            tasks_data = [task.to_dict() for task in all_tasks]

            # Get parameters
            strategy = request.query_params.get('strategy', 'smart_balance')
            limit = int(request.query_params.get('limit', 3))

            # Validate limit
            if limit < 1 or limit > 10:
                limit = 3

            # Initialize scoring engine
            try:
                engine = TaskScoringEngine(strategy=strategy)
            except ValueError as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Score tasks
            scored_tasks, errors = engine.score_tasks(tasks_data)

            # Add explanations
            for task in scored_tasks:
                task['explanation'] = engine.get_explanation(
                    task, task['priority_score']
                )

            # Get top N suggestions
            suggestions = scored_tasks[:limit]

            response_data = {
                'suggestions': suggestions,
                'count': len(suggestions),
                'strategy': strategy,
                'total_tasks': len(tasks_data)
            }

            if errors:
                response_data['errors'] = errors

            return Response(response_data, status=status.HTTP_200_OK)

        except ValueError:
            return Response(
                {'error': 'Invalid limit parameter'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Server error: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TaskListView(APIView):
    """
    API endpoint for listing all tasks.
    
    GET /api/tasks/
    Return all tasks in the database.
    """

    def get(self, request):
        """
        Get all tasks.
        
        Args:
            request: HTTP request
            
        Returns:
            JSON response with all tasks
        """
        try:
            tasks = Task.objects.all()
            tasks_data = [task.to_dict() for task in tasks]

            return Response(
                {
                    'tasks': tasks_data,
                    'count': len(tasks_data)
                },
                status=status.HTTP_200_OK
            )

        except Exception as e:
            return Response(
                {'error': f'Server error: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TaskCreateView(APIView):
    """
    API endpoint for creating a new task.
    
    POST /api/tasks/create/
    Create a new task in the database.
    """

    def post(self, request):
        """
        Create a new task.
        
        Args:
            request: HTTP request with task data
            
        Returns:
            JSON response with created task
        """
        try:
            data = request.data

            # Validate required fields
            required_fields = ['title', 'due_date', 'estimated_hours', 'importance']
            for field in required_fields:
                if field not in data:
                    return Response(
                        {'error': f'Missing required field: {field}'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            # Create task
            task = Task.objects.create(
                title=data['title'],
                due_date=data['due_date'],
                estimated_hours=data['estimated_hours'],
                importance=data['importance']
            )

            # Handle dependencies if provided
            if 'dependencies' in data and isinstance(data['dependencies'], list):
                dependencies = Task.objects.filter(id__in=data['dependencies'])
                task.dependencies.set(dependencies)

            return Response(
                {
                    'message': 'Task created successfully',
                    'task': task.to_dict()
                },
                status=status.HTTP_201_CREATED
            )

        except Exception as e:
            return Response(
                {'error': f'Server error: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
