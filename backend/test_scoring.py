"""
Unit tests for the TaskScoringEngine.

Tests cover:
- Basic priority calculation
- Urgency scoring
- Effort bonus calculation
- Circular dependency detection
- Task validation
- Edge cases (past-due, missing data, invalid inputs)
"""

from datetime import datetime, timedelta
import pytest
from scoring import TaskScoringEngine


class TestTaskScoringEngine:
    """Test suite for TaskScoringEngine."""

    def setup_method(self):
        """Set up test engine for each test."""
        self.engine = TaskScoringEngine(strategy='smart_balance')

    # ===== URGENCY SCORING TESTS =====

    def test_urgency_past_due_task(self):
        """Test that past-due tasks get highest urgency."""
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        score = self.engine.calculate_urgency_score(yesterday)
        assert score > 3.0, "Past-due tasks should have urgency > 3.0"

    def test_urgency_due_today(self):
        """Test urgency for tasks due today."""
        today = datetime.now().strftime('%Y-%m-%d')
        score = self.engine.calculate_urgency_score(today)
        assert score == 3.0, "Tasks due today should have urgency 3.0"

    def test_urgency_due_tomorrow(self):
        """Test urgency for tasks due tomorrow."""
        tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
        score = self.engine.calculate_urgency_score(tomorrow)
        assert score == 2.8, "Tasks due tomorrow should have urgency 2.8"

    def test_urgency_far_future(self):
        """Test urgency for tasks far in the future."""
        far_future = (datetime.now() + timedelta(days=100)).strftime('%Y-%m-%d')
        score = self.engine.calculate_urgency_score(far_future)
        assert score == 0.5, "Tasks far in future should have urgency 0.5"

    def test_urgency_invalid_date(self):
        """Test urgency calculation with invalid date."""
        score = self.engine.calculate_urgency_score('invalid-date')
        assert score == 1.0, "Invalid dates should default to 1.0 urgency"

    # ===== EFFORT BONUS TESTS =====

    def test_effort_bonus_very_short(self):
        """Test that very short tasks get highest bonus."""
        bonus = self.engine.calculate_effort_bonus(0.25)
        assert bonus == 30, "Tasks ≤ 0.5 hours should get 30 bonus points"

    def test_effort_bonus_short(self):
        """Test that short tasks get high bonus."""
        bonus = self.engine.calculate_effort_bonus(1)
        assert bonus == 25, "Tasks ≤ 1 hour should get 25 bonus points"

    def test_effort_bonus_medium(self):
        """Test that medium tasks get moderate bonus."""
        bonus = self.engine.calculate_effort_bonus(3)
        assert bonus == 10, "Tasks ≤ 4 hours should get 10 bonus points"

    def test_effort_bonus_long(self):
        """Test that long tasks get no bonus."""
        bonus = self.engine.calculate_effort_bonus(8)
        assert bonus == 0, "Tasks > 4 hours should get 0 bonus points"

    # ===== DEPENDENCY TESTS =====

    def test_dependency_boost_no_dependencies(self):
        """Test task with no blocking dependencies."""
        task_map = {1: {'id': 1, 'dependencies': []}}
        boost = self.engine.calculate_dependency_boost(1, task_map)
        assert boost == 0, "Task with no blockers should get 0 boost"

    def test_dependency_boost_blocks_one_task(self):
        """Test task that blocks one other task."""
        task_map = {
            1: {'id': 1, 'dependencies': []},
            2: {'id': 2, 'dependencies': [1]}
        }
        boost = self.engine.calculate_dependency_boost(1, task_map)
        assert boost == 15, "Task blocking one task should get 15 boost"

    def test_dependency_boost_blocks_multiple_tasks(self):
        """Test task that blocks multiple tasks."""
        task_map = {
            1: {'id': 1, 'dependencies': []},
            2: {'id': 2, 'dependencies': [1]},
            3: {'id': 3, 'dependencies': [1]},
            4: {'id': 4, 'dependencies': [1]}
        }
        boost = self.engine.calculate_dependency_boost(1, task_map)
        assert boost == 45, "Task blocking 3 tasks should get 45 boost (capped)"

    # ===== CIRCULAR DEPENDENCY TESTS =====

    def test_no_circular_dependency(self):
        """Test tasks with valid dependency chain."""
        tasks = [
            {'id': 1, 'title': 'Task 1', 'dependencies': []},
            {'id': 2, 'title': 'Task 2', 'dependencies': [1]},
            {'id': 3, 'title': 'Task 3', 'dependencies': [2]}
        ]
        has_cycle, nodes = self.engine.detect_circular_dependencies(tasks)
        assert not has_cycle, "Linear dependency chain should not have cycle"

    def test_simple_circular_dependency(self):
        """Test simple circular dependency (A → B → A)."""
        tasks = [
            {'id': 1, 'title': 'Task 1', 'dependencies': [2]},
            {'id': 2, 'title': 'Task 2', 'dependencies': [1]}
        ]
        has_cycle, nodes = self.engine.detect_circular_dependencies(tasks)
        assert has_cycle, "Should detect cycle between tasks 1 and 2"
        assert set(nodes) == {1, 2}, "Cycle should include both tasks"

    def test_complex_circular_dependency(self):
        """Test complex circular dependency (A → B → C → A)."""
        tasks = [
            {'id': 1, 'title': 'Task 1', 'dependencies': [3]},
            {'id': 2, 'title': 'Task 2', 'dependencies': [1]},
            {'id': 3, 'title': 'Task 3', 'dependencies': [2]}
        ]
        has_cycle, nodes = self.engine.detect_circular_dependencies(tasks)
        assert has_cycle, "Should detect 3-task cycle"

    # ===== TASK VALIDATION TESTS =====

    def test_validate_valid_task(self):
        """Test validation of correctly formatted task."""
        task = {
            'id': 1,
            'title': 'Fix bug',
            'due_date': '2025-12-31',
            'estimated_hours': 2,
            'importance': 8,
            'dependencies': []
        }
        is_valid, msg = self.engine.validate_task(task)
        assert is_valid, f"Valid task should pass validation: {msg}"

    def test_validate_missing_title(self):
        """Test validation fails for missing title."""
        task = {
            'id': 1,
            'due_date': '2025-12-31',
            'estimated_hours': 2,
            'importance': 8
        }
        is_valid, msg = self.engine.validate_task(task)
        assert not is_valid, "Should fail validation for missing title"

    def test_validate_invalid_importance(self):
        """Test validation fails for out-of-range importance."""
        task = {
            'id': 1,
            'title': 'Fix bug',
            'due_date': '2025-12-31',
            'estimated_hours': 2,
            'importance': 15  # Out of range
        }
        is_valid, msg = self.engine.validate_task(task)
        assert not is_valid, "Should fail for importance > 10"

    def test_validate_negative_effort(self):
        """Test validation fails for negative effort."""
        task = {
            'id': 1,
            'title': 'Fix bug',
            'due_date': '2025-12-31',
            'estimated_hours': -5,
            'importance': 8
        }
        is_valid, msg = self.engine.validate_task(task)
        assert not is_valid, "Should fail for negative estimated_hours"

    def test_validate_invalid_date_format(self):
        """Test validation fails for invalid date format."""
        task = {
            'id': 1,
            'title': 'Fix bug',
            'due_date': '31-12-2025',  # Wrong format
            'estimated_hours': 2,
            'importance': 8
        }
        is_valid, msg = self.engine.validate_task(task)
        assert not is_valid, "Should fail for invalid date format"

    # ===== PRIORITY SCORING TESTS =====

    def test_score_tasks_sorting(self):
        """Test that tasks are sorted by priority score."""
        tasks = [
            {
                'id': 1,
                'title': 'Low priority',
                'due_date': (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d'),
                'estimated_hours': 8,
                'importance': 2,
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'High priority',
                'due_date': datetime.now().strftime('%Y-%m-%d'),
                'estimated_hours': 1,
                'importance': 10,
                'dependencies': []
            }
        ]
        scored, errors = self.engine.score_tasks(tasks)
        assert len(scored) == 2, "Should score both tasks"
        assert scored[0]['id'] == 2, "High priority task should be first"
        assert scored[0]['priority_score'] > scored[1]['priority_score']

    def test_score_tasks_with_errors(self):
        """Test scoring with invalid task included."""
        tasks = [
            {
                'id': 1,
                'title': 'Valid task',
                'due_date': datetime.now().strftime('%Y-%m-%d'),
                'estimated_hours': 2,
                'importance': 5,
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'Invalid task',
                'due_date': '2025-12-31',
                # Missing estimated_hours and importance
            }
        ]
        scored, errors = self.engine.score_tasks(tasks)
        assert len(scored) == 1, "Should score only valid task"
        assert len(errors) > 0, "Should report errors for invalid task"

    def test_fastest_wins_strategy(self):
        """Test 'fastest wins' strategy prioritizes effort."""
        engine = TaskScoringEngine(strategy='fastest_wins')
        tasks = [
            {
                'id': 1,
                'title': 'Quick task',
                'due_date': '2099-12-31',
                'estimated_hours': 0.5,
                'importance': 2,
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'Important task',
                'due_date': '2099-12-31',
                'estimated_hours': 8,
                'importance': 10,
                'dependencies': []
            }
        ]
        scored, _ = engine.score_tasks(tasks)
        assert scored[0]['id'] == 1, "Fastest wins should prioritize quick task"

    def test_high_impact_strategy(self):
        """Test 'high_impact' strategy prioritizes importance."""
        engine = TaskScoringEngine(strategy='high_impact')
        tasks = [
            {
                'id': 1,
                'title': 'Quick unimportant task',
                'due_date': '2099-12-31',
                'estimated_hours': 0.5,
                'importance': 2,
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'Important task',
                'due_date': '2099-12-31',
                'estimated_hours': 8,
                'importance': 10,
                'dependencies': []
            }
        ]
        scored, _ = engine.score_tasks(tasks)
        assert scored[0]['id'] == 2, "High impact should prioritize importance"

    def test_deadline_driven_strategy(self):
        """Test 'deadline_driven' strategy prioritizes urgency."""
        engine = TaskScoringEngine(strategy='deadline_driven')
        today = datetime.now().strftime('%Y-%m-%d')
        tomorrow = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')

        tasks = [
            {
                'id': 1,
                'title': 'Important but distant',
                'due_date': tomorrow,
                'estimated_hours': 8,
                'importance': 10,
                'dependencies': []
            },
            {
                'id': 2,
                'title': 'Urgent but less important',
                'due_date': today,
                'estimated_hours': 8,
                'importance': 3,
                'dependencies': []
            }
        ]
        scored, _ = engine.score_tasks(tasks)
        assert scored[0]['id'] == 2, "Deadline driven should prioritize urgent task"

    # ===== EXPLANATION TESTS =====

    def test_get_explanation_overdue_task(self):
        """Test explanation for overdue task."""
        yesterday = (datetime.now() - timedelta(days=2)).strftime('%Y-%m-%d')
        task = {
            'id': 1,
            'title': 'Late task',
            'due_date': yesterday,
            'estimated_hours': 1,
            'importance': 8,
            'dependencies': []
        }
        explanation = self.engine.get_explanation(task, 100)
        assert 'Overdue' in explanation, "Should mention overdue status"
        assert 'Quick win' in explanation, "Should mention quick win"

    def test_get_explanation_has_blockers(self):
        """Test explanation for task that blocks others."""
        today = datetime.now().strftime('%Y-%m-%d')
        task = {
            'id': 1,
            'title': 'Blocking task',
            'due_date': today,
            'estimated_hours': 8,
            'importance': 5,
            'dependencies': [2, 3]
        }
        explanation = self.engine.get_explanation(task, 100)
        assert 'Depends on 2 tasks' in explanation, "Should describe incoming dependencies"
        task['dependency_boost'] = 30
        assert 'Blocks dependent tasks' in self.engine.get_explanation(task, 100)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
