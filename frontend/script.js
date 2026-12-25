/**
 * Smart Task Analyzer - Frontend JavaScript
 * Handles all frontend logic: form submission, API calls, UI updates
 */

// ============ STATE MANAGEMENT ============

let tasks = [];
let nextTaskId = 1;
let currentPlan = null;
let planVersion = 0;
let analysisVersion = 0;

const API_BASE_URL = '/api';

// ============ INITIALIZATION ============

document.addEventListener('DOMContentLoaded', function () {
     setupTabNavigation();
     setupDateDefaults();
     updateTasksDisplay();
});

// ============ TAB NAVIGATION ============

function setupTabNavigation() {
     const tabButtons = document.querySelectorAll('.tab-btn');
     const tabContents = document.querySelectorAll('.tab-content');

     tabButtons.forEach(button => {
          button.addEventListener('click', function () {
               const tabId = this.getAttribute('data-tab');

               // Deactivate all tabs
               tabButtons.forEach(btn => btn.classList.remove('active'));
               tabContents.forEach(content => content.classList.remove('active'));

               // Activate selected tab
               this.classList.add('active');
               document.getElementById(tabId).classList.add('active');
          });
     });
}

// ============ DATE DEFAULTS ============

function setupDateDefaults() {
     const today = new Date().toISOString().split('T')[0];
     document.getElementById('dueDate').value = today;
}

// ============ FORM OPERATIONS ============

function addTask() {
     const title = document.getElementById('title').value.trim();
     const dueDate = document.getElementById('dueDate').value;
     const estimatedHours = parseFloat(document.getElementById('estimatedHours').value);
     const importance = parseInt(document.getElementById('importance').value);
     const dependenciesStr = document.getElementById('dependencies').value.trim();

     // Validation
     if (!title) {
          showError('Please enter a task title');
          return;
     }
     if (!dueDate) {
          showError('Please select a due date');
          return;
     }
     if (isNaN(estimatedHours) || estimatedHours < 0) {
          showError('Please enter valid estimated hours');
          return;
     }
     if (isNaN(importance) || importance < 1 || importance > 10) {
          showError('Importance must be between 1 and 10');
          return;
     }

     // Parse dependencies
     const dependencies = dependenciesStr
          ? dependenciesStr.split(',').map(id => parseInt(id.trim())).filter(id => !isNaN(id))
          : [];

     // Create task object
     const task = {
          id: nextTaskId++,
          title: title,
          due_date: dueDate,
          estimated_hours: estimatedHours,
          importance: importance,
          dependencies: dependencies
     };

     // Add to tasks array
     tasks.push(task);

     // Clear form
     document.getElementById('title').value = '';
     document.getElementById('dueDate').value = new Date().toISOString().split('T')[0];
     document.getElementById('estimatedHours').value = '';
     document.getElementById('importance').value = '';
     document.getElementById('dependencies').value = '';

     showSuccess(`Task "${title}" added successfully!`);
     updateTasksDisplay();
}

function importJSON() {
     const jsonText = document.getElementById('jsonInput').value.trim();

     if (!jsonText) {
          showError('Please paste JSON tasks');
          return;
     }

     try {
          const importedTasks = JSON.parse(jsonText);

          if (!Array.isArray(importedTasks)) {
               showError('JSON must be an array of tasks');
               return;
          }

          // Validate each task
          for (const task of importedTasks) {
               if (!task || !Number.isInteger(task.id) || typeof task.title !== 'string' ||
                    typeof task.due_date !== 'string' || typeof task.estimated_hours !== 'number' ||
                    !Number.isFinite(task.estimated_hours) || !Number.isInteger(task.importance) ||
                    (task.dependencies != null && (!Array.isArray(task.dependencies) ||
                    !task.dependencies.every(Number.isInteger)))) {
                    showError('Each task must have: id, title, due_date, estimated_hours, importance');
                    return;
               }
          }

          // Update next ID
          const maxId = Math.max(...importedTasks.map(t => t.id), 0);
          nextTaskId = maxId + 1;

          // Add imported tasks
          tasks = importedTasks.map(task => ({ ...task, dependencies: task.dependencies ?? [] }));
          document.getElementById('jsonInput').value = '';

          showSuccess(`Successfully imported ${tasks.length} tasks!`);
          updateTasksDisplay();

     } catch (error) {
          showError(`Invalid JSON: ${error.message}`);
     }
}

function loadSampleData() {
     const today = new Date();
     const tomorrow = new Date(today);
     tomorrow.setDate(tomorrow.getDate() + 1);
     const nextWeek = new Date(today);
     nextWeek.setDate(nextWeek.getDate() + 7);

     const sampleTasks = [
          {
               id: 1,
               title: 'Fix critical login bug',
               due_date: today.toISOString().split('T')[0],
               estimated_hours: 2,
               importance: 9,
               dependencies: []
          },
          {
               id: 2,
               title: 'Design user dashboard mockups',
               due_date: tomorrow.toISOString().split('T')[0],
               estimated_hours: 4,
               importance: 8,
               dependencies: [1]
          },
          {
               id: 3,
               title: 'Write API documentation',
               due_date: nextWeek.toISOString().split('T')[0],
               estimated_hours: 3,
               importance: 6,
               dependencies: []
          },
          {
               id: 4,
               title: 'Update dependencies',
               due_date: nextWeek.toISOString().split('T')[0],
               estimated_hours: 1.5,
               importance: 7,
               dependencies: []
          },
          {
               id: 5,
               title: 'Conduct code review',
               due_date: tomorrow.toISOString().split('T')[0],
               estimated_hours: 2,
               importance: 8,
               dependencies: [1, 2]
          }
     ];

     tasks = sampleTasks;
     nextTaskId = 6;
     document.getElementById('jsonInput').value = '';

     showSuccess('Sample data loaded! (5 tasks)');
     updateTasksDisplay();
}

// ============ ANALYSIS FUNCTIONS ============

function analyzeAndDisplay() {
     if (tasks.length === 0) {
          showError('Please add at least one task to analyze');
          return;
     }

     const strategy = document.getElementById('strategy').value;

     const requestVersion = ++analysisVersion;
     // Show loading state
     const resultsSection = document.getElementById('resultsSection');
     const loadingState = document.getElementById('loadingState');
     const resultsContainer = document.getElementById('resultsContainer');
     const errorMessages = document.getElementById('errorMessages');

     resultsSection.style.display = 'block';
     loadingState.style.display = 'flex';
     resultsContainer.innerHTML = '';
     errorMessages.style.display = 'none';

     // Prepare request
     const requestData = {
          tasks: tasks,
          strategy: strategy
     };

     // Make API call
     fetch(`${API_BASE_URL}/tasks/analyze/`, {
          method: 'POST',
          headers: {
               'Content-Type': 'application/json',
          },
          body: JSON.stringify(requestData)
     })
          .then(response => {
               if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
               }
               return response.json();
          })
          .then(data => {
               if (requestVersion !== analysisVersion) return;
               loadingState.style.display = 'none';

               // Display errors if any
               if (data.errors && data.errors.length > 0) {
                    displayErrors(data.errors);
               }

               // Display scored tasks
               if (data.scored_tasks && data.scored_tasks.length > 0) {
                    displayScoredTasks(data.scored_tasks);
               }
          })
          .catch(error => {
               if (requestVersion !== analysisVersion) return;
               loadingState.style.display = 'none';
               console.error('Error:', error);
               showError(`Failed to analyze tasks: ${error.message}`);
          });
}

function displayErrors(errors) {
     const errorMessages = document.getElementById('errorMessages');
     let errorHTML = '<h4>⚠️ Issues Found:</h4>';

     errors.forEach(error => {
          if (error.type === 'circular_dependency') {
               errorHTML += `<div class="error-item">🔄 Circular dependency detected in tasks: ${escapeHtml(error.task_ids.join(', '))}</div>`;
          } else if (error.type === 'validation_error') {
               errorHTML += `<div class="error-item">❌ Task ${escapeHtml(error.task_id)}: ${escapeHtml(error.message)}</div>`;
          }
     });

     errorMessages.innerHTML = errorHTML;
     errorMessages.style.display = 'block';
}

function displayScoredTasks(scoredTasks) {
     const resultsContainer = document.getElementById('resultsContainer');
     let html = '<table class="results-table"><thead><tr>';
     html += '<th>Rank</th>';
     html += '<th>Task</th>';
     html += '<th>Due Date</th>';
     html += '<th>Hours</th>';
     html += '<th>Score</th>';
     html += '<th>Priority</th>';
     html += '<th>Explanation</th>';
     html += '</tr></thead><tbody>';

     scoredTasks.forEach((task, index) => {
          const priorityLevel = getPriorityLevel(task.priority_score);
          const priorityBadge = `<span class="priority-badge priority-${priorityLevel.class}">${priorityLevel.text}</span>`;

          html += `<tr>`;
          html += `<td><strong>${index + 1}</strong></td>`;
          html += `<td><strong>${escapeHtml(task.title)}</strong></td>`;
          html += `<td>${formatDate(task.due_date)}</td>`;
          html += `<td>${escapeHtml(task.estimated_hours)}h</td>`;
          html += `<td><strong>${task.priority_score.toFixed(2)}</strong></td>`;
          html += `<td>${priorityBadge}</td>`;
          html += `<td><small>${escapeHtml(task.explanation)}</small></td>`;
          html += `</tr>`;
     });

     html += '</tbody></table>';
     resultsContainer.innerHTML = html;
}

function getPriorityLevel(score) {
     if (score >= 200) {
          return { text: 'CRITICAL', class: 'critical' };
     } else if (score >= 150) {
          return { text: 'HIGH', class: 'high' };
     } else if (score >= 80) {
          return { text: 'MEDIUM', class: 'medium' };
     } else {
          return { text: 'LOW', class: 'low' };
     }
}

// ============ TASK LIST DISPLAY ============

function updateTasksDisplay() {
     invalidatePlan();
     analysisVersion++;
     document.getElementById('resultsSection').style.display = 'none';
     const tasksList = document.getElementById('tasksList');
     const noTasksMessage = document.getElementById('noTasksMessage');
     const taskCountHeader = document.querySelector('.tasks-list-section h2');

     // Update task count
     taskCountHeader.textContent = `Current Tasks (${tasks.length})`;

     if (tasks.length === 0) {
          tasksList.innerHTML = '';
          noTasksMessage.style.display = 'block';
          return;
     }

     noTasksMessage.style.display = 'none';

     // Create task cards
     tasksList.innerHTML = tasks.map(task => `
        <div class="task-card">
            <h3><span class="task-id">#${task.id}</span> ${escapeHtml(task.title)}</h3>
            <div class="task-info">
                <div class="task-info-item">
                    <span class="task-info-label">Due:</span>
                    <span class="task-info-value">${formatDate(task.due_date)}</span>
                </div>
                <div class="task-info-item">
                    <span class="task-info-label">Hours:</span>
                    <span class="task-info-value">${escapeHtml(task.estimated_hours)}h</span>
                </div>
                <div class="task-info-item">
                    <span class="task-info-label">Importance:</span>
                    <span class="task-info-value">${escapeHtml(task.importance)}/10</span>
                </div>
                <div class="task-info-item">
                    <span class="task-info-label">Deps:</span>
                    <span class="task-info-value">${escapeHtml(task.dependencies.length > 0 ? task.dependencies.join(', ') : 'None')}</span>
                </div>
            </div>
            <div class="task-actions">
                <button class="btn btn-secondary" onclick="deleteTask(${task.id})">Delete</button>
            </div>
        </div>
    `).join('');
}

function deleteTask(taskId) {
     if (confirm('Are you sure you want to delete this task?')) {
          tasks = tasks.filter(t => t.id !== taskId);
          updateTasksDisplay();
          showSuccess('Task deleted!');
     }
}

function clearAllTasks() {
     if (confirm('Are you sure you want to delete all tasks?')) {
          tasks = [];
          nextTaskId = 1;
          updateTasksDisplay();
          document.getElementById('resultsSection').style.display = 'none';
          showSuccess('All tasks cleared!');
     }
}

// ============ UTILITY FUNCTIONS ============

function escapeHtml(text) {
     const div = document.createElement('div');
     div.textContent = text;
     return div.innerHTML;
}

function formatDate(dateStr) {
     const date = new Date(dateStr);
     const options = { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' };
     return date.toLocaleDateString('en-US', options);
}

function showError(message) {
     console.error(message);
     alert(`❌ Error: ${message}`);
}

function showSuccess(message) {
     console.log(message);
     // Toast notification could be added here
}

// ============ DEPENDENCY-AWARE DAILY PLAN ============

function invalidatePlan() {
     currentPlan = null;
     planVersion++;
     document.getElementById('exportPlanBtn').disabled = true;
     document.getElementById('generatePlanBtn').disabled = false;
     document.getElementById('planContent').innerHTML = '';
     const status = document.getElementById('planStatus');
     status.className = 'plan-status';
     status.textContent = tasks.length ? 'Ready to build a new plan from the current tasks.' :
          'Add tasks or try the sample day, then build a plan.';
}

function onStrategyChange() {
     invalidatePlan();
     analysisVersion++;
     if (tasks.length) analyzeAndDisplay();
}

function trySamplePlan() {
     loadSampleData();
     generateDailyPlan();
}

function hoursLabel(hours) {
     return `${Number(Number(hours).toFixed(2))}h`;
}

async function generateDailyPlan() {
     const status = document.getElementById('planStatus');
     if (!tasks.length) {
          status.className = 'plan-status plan-warning';
          status.textContent = 'Add at least one task or try the sample day.';
          document.getElementById('planSection').scrollIntoView({block: 'nearest'});
          return;
     }
     const hours = Number(document.getElementById('workHours').value);
     if (!Number.isFinite(hours) || hours < .25 || hours > 24) {
          status.className = 'plan-status plan-warning';
          status.textContent = 'Choose available work hours between 0.25 and 24.';
          return;
     }
     invalidatePlan();
     const version = ++planVersion;
     const generate = document.getElementById('generatePlanBtn');
     generate.disabled = true;
     status.textContent = 'Building a dependency-aware plan…';
     try {
          const response = await fetch(`${API_BASE_URL}/tasks/plan/`, {
               method: 'POST', headers: {'Content-Type': 'application/json'},
               body: JSON.stringify({tasks, work_hours: hours, strategy: document.getElementById('strategy').value})
          });
          const plan = await response.json();
          if (version !== planVersion) return;
          if (!response.ok) throw new Error(plan.error || 'Unable to generate plan.');
          currentPlan = plan;
          renderDailyPlan(plan);
          document.getElementById('exportPlanBtn').disabled = false;
          status.textContent = `Today's plan · ${formatDate(plan.date)} · ${document.getElementById('strategy').selectedOptions[0].textContent}`;
          document.getElementById('planSection').scrollIntoView({block: 'start', behavior: 'smooth'});
     } catch (error) {
          if (version !== planVersion) return;
          status.className = 'plan-status plan-warning';
          status.textContent = error.message || 'Unable to generate plan.';
     } finally {
          if (version === planVersion) generate.disabled = false;
     }
}

function renderDailyPlan(plan) {
     const i = plan.insights;
     const utilization = Math.max(0, Math.min(100, plan.planned_hours / plan.work_hours * 100));
     const scheduled = plan.scheduled.length ? plan.scheduled.map((task, index) => `
          <li class="plan-step">
               <span class="step-number">${String(index + 1).padStart(2, '0')}</span>
               <div class="step-main">
                    <h4>${escapeHtml(task.title)} <span class="task-id">#${task.id}</span></h4>
                    <p>${escapeHtml(task.reason)}</p>
                    <div class="step-meta"><span>Due ${formatDate(task.due_date)}</span>
                         <span>Score ${Number(task.priority_score).toFixed(1)}</span>
                         ${task.dependencies.length ? `<span>After ${task.dependencies.map(id => '#' + id).join(', ')}</span>` : '<span>No prerequisites</span>'}</div>
               </div>
               <div class="step-time"><strong>${hoursLabel(task.estimated_hours)}</strong>
                    <small>${hoursLabel(task.start_hour)} – ${hoursLabel(task.end_hour)}</small></div>
          </li>`).join('') : '<li class="empty-plan">No complete task can fit yet. Resolve the blockers or increase available time.</li>';
     const deferred = plan.unscheduled.length ? plan.unscheduled.map(task => `
          <div class="deferred-card">
               <div class="deferred-top"><strong>${escapeHtml(task.title)} <span class="task-id">#${task.id}</span></strong>
                    <span class="status-chip status-${task.status}">${task.status}</span></div>
               <p>${task.reasons.map(reason => escapeHtml(reason)).join(' ')}</p>
               <small>${hoursLabel(task.estimated_hours)} · Due ${formatDate(task.due_date)}
                    ${task.deadline_risk ? ' · <span class="risk-text">Deadline risk</span>' : ''}</small>
          </div>`).join('') : '<p class="empty-plan">Every task fits within your available hours.</p>';
     const edges = plan.dependency_edges.slice(0, 60).map(edge => `
          <div class="dependency-edge">
               <span>#${edge.prerequisite_id}</span><span class="edge-arrow" aria-label="must precede">→</span><span>#${edge.task_id}</span>
               <span class="status-chip status-${edge.status}">${edge.status}</span>
          </div>`).join('');
     document.getElementById('planContent').innerHTML = `
          <div class="metric-grid">
               <article class="metric metric-capacity"><span>Capacity used</span><strong>${hoursLabel(plan.planned_hours)} <small>/ ${hoursLabel(plan.work_hours)}</small></strong>
                    <div class="capacity-track" role="progressbar" aria-label="Capacity used" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(utilization)}"><span style="width:${utilization.toFixed(2)}%"></span></div><small>${hoursLabel(plan.remaining_hours)} remaining</small></article>
               <article class="metric"><span>Scheduled</span><strong>${i.scheduled} <small>/ ${i.total_tasks}</small></strong><small>Ready within available hours</small></article>
               <article class="metric"><span>Blocked</span><strong class="${i.blocked ? 'risk-text' : ''}">${i.blocked}</strong><small>Missing or circular prerequisites</small></article>
               <article class="metric"><span>Deadline risk</span><strong class="${i.deadline_risk ? 'risk-text' : ''}">${i.deadline_risk}</strong><small>Due today or overdue, not scheduled</small></article>
          </div>
          <div class="insight-strip"><span><strong>${i.overdue}</strong> overdue</span><span><strong>${i.due_today}</strong> due today</span><span><strong>${i.deferred}</strong> capacity deferred</span><span><strong>${i.dependency_edges}</strong> dependencies</span></div>
          <div class="plan-layout">
               <div>
                    <h3>Execution order <span class="count-label">${i.scheduled} planned</span></h3>
                    <p class="muted">Time offsets are cumulative work hours, not calendar appointments. Prerequisites appear before dependent tasks.</p>
                    <ol class="plan-timeline">${scheduled}</ol>
               </div>
               <div>
                    <h3>Not scheduled <span class="count-label">${plan.unscheduled.length} tasks</span></h3>
                    <p class="muted">Understand what's blocked or doesn't fit today.</p>
                    <div class="deferred-list">${deferred}</div>
               </div>
          </div>
          <details class="dependency-panel">
               <summary>Dependency insights <span class="count-label">${i.dependency_edges} links</span></summary>
               <p class="muted">Each prerequisite must run before the task on the right. The status describes the prerequisite.</p>
               <div class="dependency-grid">${edges || '<p>No prerequisite links in this task set.</p>'}</div>
               ${plan.dependency_edges.length > 60 ? '<small>Showing the first 60 links.</small>' : ''}
          </details>
          <p class="algorithm-note">Method: ${escapeHtml(plan.method)} This is a feasible work plan, not a globally optimal schedule. It uses task estimates and does not split tasks or book calendar time.</p>`;
}

function csvCell(value) {
     let text = String(value ?? '');
     if (/^[\s]*[=+\-@]/.test(text) || /^[\t\r\n]/.test(text)) text = "'" + text;
     return '"' + text.replace(/"/g, '""') + '"';
}

function exportDailyPlan() {
     if (!currentPlan) return;
     const rows = [['Status','Order','Task ID','Task','Hours','Due date','Priority score','Start offset (h)','End offset (h)','Prerequisite IDs','Reason']];
     currentPlan.scheduled.forEach((t, index) => rows.push(['Scheduled', index + 1, t.id, t.title, t.estimated_hours, t.due_date, t.priority_score, t.start_hour, t.end_hour, t.dependencies.join('; '), t.reason]));
     currentPlan.unscheduled.forEach(t => rows.push([t.status, '', t.id, t.title, t.estimated_hours, t.due_date, t.priority_score, '', '', t.dependencies.join('; '), t.reasons.join(' ')]));
     const csv = '\uFEFF' + rows.map(row => row.map(csvCell).join(',')).join('\r\n');
     const url = URL.createObjectURL(new Blob([csv], {type: 'text/csv;charset=utf-8'}));
     const link = document.createElement('a');
     link.href = url; link.download = `daily-plan-${currentPlan.date}.csv`;
     document.body.appendChild(link); link.click(); link.remove();
     setTimeout(() => URL.revokeObjectURL(url), 1000);
}
