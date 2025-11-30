"""
Django REST Framework serializers for tasks.

Serializers handle:
- Converting Django models to JSON and vice versa
- Input validation at API level
- Output formatting for API responses
"""

from rest_framework import serializers
from models import Task


class TaskSerializer(serializers.ModelSerializer):
    """Serializer for Task model."""

    class Meta:
        model = Task
        fields = [
            'id', 'title', 'due_date', 'estimated_hours',
            'importance', 'dependencies', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def validate_importance(self, value):
        """Validate importance is between 1 and 10."""
        if not 1 <= value <= 10:
            raise serializers.ValidationError(
                "Importance must be between 1 and 10"
            )
        return value

    def validate_estimated_hours(self, value):
        """Validate estimated_hours is non-negative."""
        if value < 0:
            raise serializers.ValidationError(
                "Estimated hours cannot be negative"
            )
        return value


class TaskAnalysisSerializer(serializers.Serializer):
    """Serializer for task analysis requests/responses."""

    tasks = TaskSerializer(many=True)
    strategy = serializers.ChoiceField(
        choices=['fastest_wins', 'high_impact', 'deadline_driven', 'smart_balance'],
        default='smart_balance'
    )


class ScoredTaskSerializer(serializers.Serializer):
    """Serializer for scored task response."""

    id = serializers.IntegerField()
    title = serializers.CharField()
    due_date = serializers.CharField()
    estimated_hours = serializers.FloatField()
    importance = serializers.IntegerField()
    dependencies = serializers.ListField(child=serializers.IntegerField())
    priority_score = serializers.FloatField()
    explanation = serializers.CharField()
