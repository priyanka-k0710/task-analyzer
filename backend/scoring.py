"""
Scoring engine for Smart Task Analyzer.

Implements:
- urgency scoring
- effort bonus
- dependency boost
- circular dependency detection
- task validation
- strategy-based priority scoring
- explanation generation
"""

from datetime import datetime
from typing import List, Dict, Tuple, Any


class TaskScoringEngine:
    """
    Main scoring engine used by tests and API.
    """

    def __init__(self, strategy: str = "smart_balance"):
        # allowed strategies: smart_balance, fastest_wins, high_impact, deadline_driven
        self.strategy = strategy

    # ====== URGENCY SCORING ======

    def _parse_date(self, date_str: str) -> datetime | None:
        """Parse YYYY-MM-DD; return None if invalid."""
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except Exception:
            return None

    def calculate_urgency_score(self, due_date_str: str) -> float:
        """
        Calculate urgency based on due date.

        Rules expected by tests:
        - Past-due: > 3.0 (increase by 0.5 per day late)
        - Due today: 3.0
        - Due tomorrow: 2.8
        - Far future (e.g., 100 days): 0.5
        - Invalid date: 1.0
        """
        due = self._parse_date(due_date_str)
        if not due:
            # invalid date
            return 1.0

        today = datetime.now().date()
        delta_days = (due.date() - today).days

        if delta_days < 0:
            # past due: base 3.0 + 0.5 per day late
            days_late = abs(delta_days)
            return 3.0 + days_late * 0.5
        elif delta_days == 0:
            # due today
            return 3.0
        elif delta_days == 1:
            # due tomorrow
            return 2.8
        elif delta_days > 30:
            # far in future
            return 0.5
        else:
            # between 2 and 30 days in future: scale between 2.5 and 0.6 roughly
            # simple linear falloff
            return max(0.6, 2.5 - (delta_days - 2) * 0.07)

    # ====== EFFORT BONUS ======

    def calculate_effort_bonus(self, hours: float) -> int:
        """
        Effort bonus rules (as per README/tests):
        - ≤ 0.5 h: 30
        - ≤ 1 h: 25
        - ≤ 2 h: 20
        - ≤ 4 h: 10
        - > 4 h: 0
        """
        if hours <= 0.5:
            return 30
        if hours <= 1:
            return 25
        if hours <= 2:
            return 20
        if hours <= 4:
            return 10
        return 0

    # ====== DEPENDENCY BOOST ======

    def calculate_dependency_boost(self, task_id: int, task_map: Dict[int, Dict]) -> int:
        """
        Each task this task blocks gives +15 points.
        Cap total boost at 50.

        task_map: {id: {id, dependencies: [...]}}
        where "dependencies" is list of ids this task depends ON.
        That means: if X is in Y.dependencies, then X blocks Y.
        """
        blocks_count = 0
        for other_id, other in task_map.items():
            if other_id == task_id:
                continue
            deps = other.get("dependencies") or []
            if task_id in deps:
                blocks_count += 1
        boost = blocks_count * 15
        return min(boost, 50)

    # ====== CIRCULAR DEPENDENCIES ======

    def detect_circular_dependencies(
        self, tasks: List[Dict[str, Any]]
    ) -> Tuple[bool, List[int]]:
        """
        Detect cycles using DFS.
        Returns (has_cycle, list_of_node_ids_in_cycle_or_empty).
        """
        graph: Dict[int, List[int]] = {}
        for t in tasks:
            tid = t.get("id")
            deps = t.get("dependencies") or []
            graph[tid] = list(deps)

        visited: Dict[int, int] = {}  # 0 = unvisited, 1 = visiting, 2 = done
        stack: List[int] = []
        cycle_nodes: List[int] = []

        def dfs(node: int) -> bool:
            nonlocal cycle_nodes
            visited[node] = 1
            stack.append(node)
            for nxt in graph.get(node, []):
                if visited.get(nxt, 0) == 0:
                    if dfs(nxt):
                        return True
                elif visited.get(nxt) == 1:
                    # found cycle; collect nodes from nxt to end of stack
                    if not cycle_nodes:
                        if nxt in stack:
                            idx = stack.index(nxt)
                            cycle_nodes = stack[idx:].copy()
                    return True
            stack.pop()
            visited[node] = 2
            return False

        for node in graph.keys():
            if visited.get(node, 0) == 0:
                if dfs(node):
                    return True, cycle_nodes

        return False, []

    # ====== VALIDATION ======

    def _has_key(self, task: Dict, key: str) -> bool:
        return key in task and task[key] is not None

    def validate_task(self, task: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validate that task has required fields with valid values.

        Required:
        - id
        - title (non-empty)
        - due_date (YYYY-MM-DD)
        - estimated_hours (>= 0)
        - importance (1-10)
        """
        # title
        if not self._has_key(task, "title") or not str(task["title"]).strip():
            return False, "Missing or empty title"

        # due_date
        if not self._has_key(task, "due_date"):
            return False, "Missing due_date"
        if not self._parse_date(str(task["due_date"])):
            return False, "Invalid due_date format, expected YYYY-MM-DD"

        # estimated_hours
        if not self._has_key(task, "estimated_hours"):
            return False, "Missing estimated_hours"
        try:
            hours = float(task["estimated_hours"])
        except Exception:
            return False, "estimated_hours must be a number"
        if hours < 0:
            return False, "estimated_hours cannot be negative"

        # importance
        if not self._has_key(task, "importance"):
            return False, "Missing importance"
        try:
            imp = int(task["importance"])
        except Exception:
            return False, "importance must be an integer"
        if not (1 <= imp <= 10):
            return False, "importance must be between 1 and 10"

        # dependencies (optional, but if present must be list of ints)
        deps = task.get("dependencies", [])
        if deps is not None:
            if not isinstance(deps, list):
                return False, "dependencies must be a list"
            try:
                _ = [int(d) for d in deps]
            except Exception:
                return False, "dependencies must contain only integers"

        return True, "OK"

    # ====== PRIORITY SCORING ======

    def _base_score(
        self,
        urgency: float,
        importance: int,
        effort_bonus: int,
        dependency_boost: int,
    ) -> float:
        """
        Combine components based on strategy.
        """
        if self.strategy == "fastest_wins":
            # Emphasize effort bonus
            return (effort_bonus * 2) + (urgency * importance)
        elif self.strategy == "high_impact":
            # Emphasize importance
            return (importance * 10) + urgency + effort_bonus
        elif self.strategy == "deadline_driven":
            # Emphasize urgency
            return (urgency * importance * 15) + effort_bonus
        else:
            # smart_balance default
            return (urgency * importance * 10) + effort_bonus + dependency_boost

    def score_tasks(
        self, tasks: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Validate, detect cycles, compute scores, sort by score desc.

        Returns (scored_tasks, errors_list).
        """
        errors: List[Dict[str, Any]] = []
        valid_tasks: List[Dict[str, Any]] = []

        # validation
        for t in tasks:
            is_valid, msg = self.validate_task(t)
            if not is_valid:
                errors.append(
                    {
                        "type": "validation_error",
                        "task_id": t.get("id"),
                        "message": msg,
                    }
                )
            else:
                valid_tasks.append(t)

        # circular dependency detection
        if valid_tasks:
            has_cycle, nodes = self.detect_circular_dependencies(valid_tasks)
            if has_cycle:
                errors.append(
                    {
                        "type": "circular_dependency",
                        "task_ids": nodes,
                    }
                )

        # build task map for dependency boost
        task_map = {t["id"]: t for t in valid_tasks}

        scored_tasks: List[Dict[str, Any]] = []

        for t in valid_tasks:
            tid = t["id"]
            due_str = str(t["due_date"])
            hours = float(t["estimated_hours"])
            importance = int(t["importance"])

            urgency = self.calculate_urgency_score(due_str)
            effort_bonus = self.calculate_effort_bonus(hours)
            dep_boost = self.calculate_dependency_boost(tid, task_map)

            score = self._base_score(
                urgency=urgency,
                importance=importance,
                effort_bonus=effort_bonus,
                dependency_boost=dep_boost,
            )

            scored = dict(t)
            scored["priority_score"] = float(score)
            scored["urgency_score"] = float(urgency)
            scored["effort_bonus"] = effort_bonus
            scored["dependency_boost"] = dep_boost
            scored["explanation"] = self.get_explanation(scored, score)
            scored_tasks.append(scored)

        # sort high to low
        scored_tasks.sort(key=lambda x: x["priority_score"], reverse=True)

        return scored_tasks, errors

    # ====== EXPLANATION ======

    def get_explanation(self, task: Dict[str, Any], score: float) -> str:
        """
        Build a human-readable explanation string.

        Tests expect:
        - For overdue task: explanation contains 'Overdue' and 'Quick win'
        - For blockers: contains 'Blocks'
        """
        parts: List[str] = []

        # overdue?
        due = self._parse_date(str(task.get("due_date")))
        if due:
            today = datetime.now().date()
            delta = (due.date() - today).days
            if delta < 0:
                parts.append("Overdue")

        # quick win?
        hours = float(task.get("estimated_hours", 0))
        if self.calculate_effort_bonus(hours) >= 20:
            parts.append("Quick win")

        # Incoming dependencies and outgoing blockers are different.
        if task.get("dependency_boost", 0) > 0:
            parts.append("Blocks dependent tasks")
        deps = task.get("dependencies") or []
        if deps:
            parts.append(f"Depends on {len(deps)} task" + ("s" if len(deps) != 1 else ""))

        # importance
        imp = task.get("importance")
        if isinstance(imp, int) or isinstance(imp, float):
            if imp >= 8:
                parts.append("High importance")
            elif imp <= 3:
                parts.append("Low importance")

        if not parts:
            parts.append("Balanced factors")

        return " • ".join(parts)
