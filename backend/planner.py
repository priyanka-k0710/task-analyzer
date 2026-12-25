"""Dependency-aware daily planning on top of the existing scoring engine.

The planner is greedy, deterministic, and never starts a task before its
prerequisites have been scheduled. It is not a global optimizer.
"""
from datetime import date
from math import isfinite
from scoring import TaskScoringEngine

STRATEGIES = ("smart_balance", "fastest_wins", "high_impact", "deadline_driven")
EPSILON = 1e-8


def _number(value):
    return type(value) is int or (type(value) is float and isfinite(value))


def _normalize(payload):
    if not isinstance(payload, dict):
        raise ValueError("Request must be a JSON object.")
    budget = payload.get("work_hours", 8)
    if not _number(budget) or not 0.25 <= budget <= 24:
        raise ValueError("Available work hours must be between 0.25 and 24.")
    strategy = payload.get("strategy", "smart_balance")
    if strategy not in STRATEGIES:
        raise ValueError("Unknown scoring strategy.")
    raw = payload.get("tasks")
    if not isinstance(raw, list) or not 1 <= len(raw) <= 100:
        raise ValueError("Provide 1 to 100 tasks.")
    tasks, seen = [], set()
    for i, task in enumerate(raw, 1):
        if not isinstance(task, dict):
            raise ValueError(f"Task {i}: expected an object.")
        tid = task.get("id")
        if type(tid) is not int or not 1 <= tid <= 2_147_483_647 or tid in seen:
            raise ValueError(f"Task {i}: ID must be a unique positive integer.")
        seen.add(tid)
        title = task.get("title")
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 255:
            raise ValueError(f"Task #{tid}: title must be 1–255 characters.")
        due = task.get("due_date")
        try:
            if not isinstance(due, str) or date.fromisoformat(due).isoformat() != due:
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError(f"Task #{tid}: use a valid YYYY-MM-DD deadline.") from None
        hours = task.get("estimated_hours")
        if not _number(hours) or not 0 <= hours <= 1000:
            raise ValueError(f"Task #{tid}: estimated hours must be between 0 and 1,000.")
        importance = task.get("importance")
        if type(importance) is not int or not 1 <= importance <= 10:
            raise ValueError(f"Task #{tid}: importance must be an integer from 1 to 10.")
        deps = task.get("dependencies", [])
        if not isinstance(deps, list) or len(deps) > 100 or any(
            type(dep) is not int or not 1 <= dep <= 2_147_483_647 for dep in deps
        ):
            raise ValueError(f"Task #{tid}: dependencies must be positive integer IDs.")
        tasks.append({"id": tid, "title": title.strip(), "due_date": due,
                      "estimated_hours": float(hours), "importance": importance,
                      "dependencies": sorted(set(deps))})
    return tasks, float(budget), strategy


def _cycle_nodes(graph):
    """Tarjan's strongly connected components; include all cycle members."""
    counter, indices, low = 0, {}, {}
    stack, active, cyclic = [], set(), set()

    def visit(node):
        nonlocal counter
        indices[node] = low[node] = counter
        counter += 1
        stack.append(node)
        active.add(node)
        for dep in graph[node]:
            if dep not in graph:
                continue
            if dep not in indices:
                visit(dep)
                low[node] = min(low[node], low[dep])
            elif dep in active:
                low[node] = min(low[node], indices[dep])
        if low[node] == indices[node]:
            component = []
            while stack:
                item = stack.pop()
                active.remove(item)
                component.append(item)
                if item == node:
                    break
            if len(component) > 1 or node in graph[node]:
                cyclic.update(component)

    for node in graph:
        if node not in indices:
            visit(node)
    return cyclic


def make_daily_plan(payload):
    tasks, budget, strategy = _normalize(payload)
    today = date.today().isoformat()
    by_id = {task["id"]: task for task in tasks}
    graph = {tid: task["dependencies"] for tid, task in by_id.items()}
    scored, _ = TaskScoringEngine(strategy=strategy).score_tasks(tasks)
    scores = {task["id"]: task["priority_score"] for task in scored}
    actions = {tid: task for tid, task in by_id.items()}
    cycles = _cycle_nodes(graph)
    missing = {tid: [dep for dep in deps if dep not in by_id] for tid, deps in graph.items()}
    blocked = {tid for tid, deps in missing.items() if deps} | cycles
    # Unscheduled descendants of permanently blocked prerequisites are blocked too.
    while True:
        extra = {tid for tid, deps in graph.items() if any(dep in blocked for dep in deps)} - blocked
        if not extra:
            break
        blocked.update(extra)

    scheduled, completed = [], set()
    used = 0.0
    pending = set(by_id) - blocked
    while pending:
        eligible = [
            tid for tid in pending
            if all(dep in completed for dep in graph[tid])
            and actions[tid]["estimated_hours"] <= budget - used + EPSILON
        ]
        if not eligible:
            break
        # Use original score, then earlier deadline, then lower ID for stable ties.
        tid = min(eligible, key=lambda key: (-scores[key], actions[key]["due_date"], key))
        task = actions[tid]
        hours = task["estimated_hours"]
        start = used
        used = round(used + hours, 8)
        reason = "Ready; highest-ranked task that fits the remaining time."
        if graph[tid]:
            reason = "Prerequisites scheduled earlier; task fits the remaining time."
        scheduled.append({**task, "priority_score": scores[tid], "start_hour": round(start, 6),
                          "end_hour": round(used, 6), "reason": reason})
        completed.add(tid)
        pending.remove(tid)

    deferred = []
    for tid in sorted(set(by_id) - completed, key=lambda t: (-scores[t], actions[t]["due_date"], t)):
        task = actions[tid]
        reasons = []
        if tid in cycles:
            reasons.append("Circular dependency: resolve the cycle before scheduling.")
        if missing[tid]:
            reasons.append("Missing prerequisite IDs: " + ", ".join(f"#{dep}" for dep in missing[tid]) + ".")
        if tid in blocked:
            upstream = [dep for dep in graph[tid] if dep in blocked and dep != tid]
            if upstream and tid not in cycles:
                reasons.append("Blocked by prerequisite(s) " + ", ".join(f"#{dep}" for dep in upstream) + ".")
        else:
            unplanned = [dep for dep in graph[tid] if dep not in completed]
            if unplanned:
                reasons.append("Waiting for deferred prerequisite(s) " + ", ".join(f"#{dep}" for dep in unplanned) + ".")
            if task["estimated_hours"] > budget - used + EPSILON:
                reasons.append("Insufficient remaining work hours; consider splitting the task.")
            if not reasons:
                reasons.append("Does not fit within today's dependency-aware plan.")
        deferred.append({**task, "priority_score": scores[tid], "status": "blocked" if tid in blocked else "deferred",
                         "reasons": reasons, "deadline_risk": task["due_date"] <= today})

    at_risk = [task for task in deferred if task["deadline_risk"]]
    overdue = sum(task["due_date"] < today for task in tasks)
    due_today = sum(task["due_date"] == today for task in tasks)
    # Show concrete dependency edges alongside the scheduling insights.
    edges = [{"task_id": tid, "prerequisite_id": dep,
              "status": "missing" if dep not in by_id else "blocked" if dep in blocked else
                        "scheduled" if dep in completed else "deferred"}
             for tid, deps in graph.items() for dep in deps]
    return {
        "date": today, "strategy": strategy, "work_hours": budget,
        "planned_hours": round(used, 6), "remaining_hours": round(max(0, budget - used), 6),
        "scheduled": scheduled, "unscheduled": deferred,
        "insights": {"total_tasks": len(tasks), "scheduled": len(scheduled), "blocked": len(blocked),
                     "deferred": len(deferred) - len(blocked), "overdue": overdue, "due_today": due_today,
                     "deadline_risk": len(at_risk), "dependency_edges": len(edges)},
        "dependency_edges": edges,
        "method": "Greedy priority scheduling with prerequisite ordering and whole-task capacity constraints.",
    }
