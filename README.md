# 🚀 Smart Task Analyzer

**Intelligently score and prioritize tasks based on urgency, importance, effort, and dependencies.**

A full-stack web application that helps you identify which tasks to work on first using an advanced priority-scoring algorithm.

---

## ✨ Features

- 🤖 **Multi-factor Priority Scoring** - Considers urgency, importance, effort, and dependencies
- 🎯 **4 Different Strategies** - Smart Balance, Fastest Wins, High Impact, Deadline Driven
- 🔗 **Circular Dependency Detection** - Prevents impossible task chains
- ✅ **Comprehensive Validation** - Ensures data integrity at every step
- 📊 **Visual Priority Indicators** - Color-coded priority badges (Critical, High, Medium, Low)
- 🎨 **Responsive Modern UI** - Works on desktop, tablet, and mobile
- ⚡ **Real-time API Integration** - Fast response times
- 📋 **Interactive Task Management** - Add, edit, delete, and analyze tasks

---

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [Algorithm Explanation](#algorithm-explanation)
- [API Documentation](#api-documentation)
- [Testing](#testing)

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Modern web browser

### Installation

1. **Install Dependencies**
cd backend
pip install -r requirements.txt

2. **Setup Database**
python manage.py migrate

3. **Run Tests**
python -m pytest test_scoring.py -v

4. **Start Backend**
python manage.py runserver

5. **Start Frontend (new terminal)**
cd frontend
python -m http.server 5000

6. **Open in Browser**
http://localhost:5000/index.html

---

## 📁 Project Structure

task-analyzer/
├── backend/
│ ├── requirements.txt
│ ├── manage.py
│ ├── settings.py
│ ├── models.py
│ ├── views.py
│ ├── urls.py
│ ├── serializers.py
│ ├── scoring.py (Core algorithm)
│ ├── test_scoring.py (25+ tests)
│ └── task_analyzer/
│ └── urls.py
│
├── frontend/
│ ├── index.html
│ ├── styles.css
│ └── script.js
│
├── README.md
├── SUBMISSION.md
└── .gitignore

---

## 🧠 Algorithm Explanation

### Priority Scoring Formula

The algorithm evaluates **4 factors**:

#### 1. Urgency Score (0.5 to 3.0+)
- Past-due: 3.0 + (days_late × 0.5)
- Due today: 3.0
- Due tomorrow: 2.8
- Far future: 0.5

#### 2. Effort Bonus (0 to 30 points)
- ≤ 0.5 hours: 30 points
- ≤ 1 hour: 25 points
- ≤ 2 hours: 20 points
- ≤ 4 hours: 10 points
- > 4 hours: 0 points

#### 3. Dependency Boost (0 to 50 points)
- Each task blocked: +15 points (capped at 50)

#### 4. Importance Score (1-10)
- User-provided rating

### Scoring Strategies

**Smart Balance (Default):**
score = (urgency × importance × 10) + effort_bonus + dependency_boost

**Fastest Wins:**
score = (effort_bonus × 2) + (urgency × importance)


**High Impact:**
score = (importance × 10) + urgency + effort_bonus


**Deadline Driven:**
score = (urgency × importance × 15) + effort_bonus


---

## 📡 API Documentation

### Base URL
http://localhost:8000/api


### Endpoints

#### Analyze Tasks
POST /tasks/analyze/


Request:
{
"tasks": [
{
"id": 1,
"title": "Fix login bug",
"due_date": "2025-12-01",
"estimated_hours": 2,
"importance": 9,
"dependencies": []
}
],
"strategy": "smart_balance"
}


Response:
{
"scored_tasks": [
{
"id": 1,
"title": "Fix login bug",
"priority_score": 310,
"explanation": "🔴 Due today - ⭐ High importance - ✨ Quick win (2h)",
"due_date": "2025-12-01",
"estimated_hours": 2,
"importance": 9,
"dependencies": []
}
],
"count": 1,
"strategy": "smart_balance",
"errors": []
}


#### Get Suggestions
GET /tasks/suggest/?strategy=smart_balance&limit=3


#### List All Tasks
GET /tasks/


#### Create Task
POST /tasks/create/

 

---

## 🧪 Testing

### Run All Tests
cd backend
python -m pytest test_scoring.py -v


### Expected Output
======================== 25 passed in 0.43s ========================


### Test Coverage
- Urgency calculations
- Effort bonus calculations
- Dependency detection
- Circular dependency detection
- Task validation
- Priority scoring
- All 4 strategies

---

## 🏗️ Design Decisions

1. **Multi-Factor Scoring** - Better decisions with multiple factors
2. **Exponential Urgency** - Past-due tasks become increasingly urgent
3. **Effort Bonus** - Prioritizes quick wins for momentum
4. **Strategy Pattern** - Different prioritization approaches
5. **REST API** - Scalable, separates frontend and backend

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| Port 8000 in use | Use `python manage.py runserver 8001` |
| Module not found | Activate venv and run `pip install -r requirements.txt` |
| Frontend won't load | Make sure backend is running at localhost:8000 |
| Tests fail | Run `python manage.py migrate` first |

---

## 📄 License

Singularium Internship Assignment 2025

---

## 👤 Author

Singularium Internship Team  
December 2025

---

**Ready to prioritize your tasks intelligently! 🚀**