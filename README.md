# TaskFlow — Task Management Web Application

A responsive, full-stack **Task Management Web Application** built with **Python, Django, SQLite, HTML5, CSS3, Bootstrap 5, and JavaScript**. Designed to be clean, beginner-friendly, secure, and ready for internship submission or GitHub portfolio use.

## Features

- **User Authentication**
  - User Registration with email uniqueness and strong password validation
  - Secure Login & CSRF-protected POST Logout
  - Strict per-user task isolation (`404` when attempting to access another user's tasks)
- **Interactive Dashboard**
  - Personalized time-of-day greeting with username
  - Clickable summary cards: **Total Tasks**, **Pending Tasks**, **Completed**, and **Overdue Tasks**
  - Animated completion progress ring & status breakdown bars
  - Priority distribution bars (**High**, **Medium**, **Low**)
  - Quick lists for **Overdue Tasks** and **Upcoming Deadlines**
- **Complete Task Management (CRUD)**
  - Create, View (list & detail), Update, and Delete tasks
  - Dedicated delete confirmation page **and** quick-delete modal
  - One-click **Mark Completed / Reopen** tracking with automatic `completed_at` timestamp
- **Search, Filter & Sort**
  - Search by title or description (press `/` to focus quickly)
  - Filter by status (`Pending`, `In Progress`, `Completed`, `Overdue`) and priority (`High`, `Medium`, `Low`)
  - Date-based filtering (presets: Today, Next 7 Days, Upcoming, Overdue, plus custom Due From / Due To range)
  - Sort by due date, priority, status, title (A–Z / Z–A), or creation date
  - Pagination (10 tasks/page) preserving all active filters
- **Responsive Modern UI**
  - Persistent dark-slate sidebar on desktop (`lg+`) and collapsible offcanvas sidebar on mobile
  - Bootstrap 5 top navigation bar, semantic status/priority pills, clean typography
  - Both server-side Django form validation and client-side Bootstrap/date-range validation
  - Dismissible success, warning, info, and error flash messages

## Project Structure

```text
Task Mgmt Application/
├── manage.py
├── requirements.txt
├── .gitignore
├── README.md
├── db.sqlite3                 # Created after running migrations
├── project/                   # Django project configuration
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── app/                       # Main Task Management Django app
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   ├── views.py
│   └── migrations/
│       └── __init__.py
├── templates/
│   ├── base.html
│   ├── auth/
│   │   ├── login.html
│   │   └── register.html
│   └── tasks/
│       ├── dashboard.html
│       ├── task_list.html
│       ├── task_form.html
│       ├── task_detail.html
│       └── task_confirm_delete.html
└── static/
    ├── css/
    │   └── styles.css
    └── js/
        └── main.js
```

## Step-by-Step Setup in VS Code

### 1. Open the Project in VS Code
1. Launch VS Code.
2. Go to **File → Open Folder...** and select `Task Mgmt Application`.
3. Open a terminal inside VS Code (**Terminal → New Terminal** or `` Ctrl+` ``).

### 2. Create & Activate a Virtual Environment
```powershell
# Windows (PowerShell)
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use `.\.venv\Scripts\activate.bat` in Command Prompt.)*

```bash
# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Apply Database Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. (Optional) Create an Admin Superuser
```bash
python manage.py createsuperuser
```
Access the Django admin panel at `http://127.0.0.1:8000/admin/`.

### 6. Run the Development Server
```bash
python manage.py runserver
```
Open your browser and visit **http://127.0.0.1:8000/**.

### 7. Run Automated Tests
```bash
python manage.py test
```

## Application Routes

| URL | Name | Description |
|-----|------|-------------|
| `/register/` | `register` | Create a new user account |
| `/login/` | `login` | Sign in to your account |
| `/logout/` | `logout` | Sign out (POST only) |
| `/` | `dashboard` | Dashboard summary & analytics |
| `/tasks/` | `task_list` | Search, filter, sort & paginate tasks |
| `/tasks/add/` | `task_create` | Create a new task |
| `/tasks/<id>/` | `task_detail` | View full task details |
| `/tasks/<id>/edit/` | `task_update` | Edit an existing task |
| `/tasks/<id>/delete/` | `task_delete` | Delete confirmation & removal |
| `/tasks/<id>/toggle-complete/` | `task_toggle_complete` | Quick-toggle Completed / Pending (POST) |

## Tech Stack

- **Backend:** Python 3.13, Django 5.2
- **Database:** SQLite 3
- **Frontend:** HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons, Vanilla JavaScript
