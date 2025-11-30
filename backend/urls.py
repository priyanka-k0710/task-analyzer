from django.urls import path
from views import (
    TaskAnalyzeView, TaskSuggestView, TaskListView, TaskCreateView
)

app_name = 'tasks'

urlpatterns = [
    path('analyze/', TaskAnalyzeView.as_view(), name='analyze'),
    path('suggest/', TaskSuggestView.as_view(), name='suggest'),
    path('', TaskListView.as_view(), name='list'),
    path('create/', TaskCreateView.as_view(), name='create'),
]
