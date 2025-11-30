from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class Task(models.Model):
    """Task model for storing task information."""
    title = models.CharField(max_length=255)
    due_date = models.DateField()
    estimated_hours = models.FloatField(validators=[MinValueValidator(0)])
    importance = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    dependencies = models.ManyToManyField(
        'self', blank=True, symmetrical=False, related_name='dependents'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = 'backend'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def to_dict(self):
        """Convert task to dictionary format for API."""
        return {
            'id': self.id,
            'title': self.title,
            'due_date': self.due_date.strftime('%Y-%m-%d'),
            'estimated_hours': self.estimated_hours,
            'importance': self.importance,
            'dependencies': list(self.dependencies.values_list('id', flat=True))
        }
