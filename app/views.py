"""
Views for authentication, dashboard analytics, and user-scoped task CRUD.
"""

from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Case, IntegerField, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import LoginForm, RegisterForm, TaskForm
from .models import Task

ALLOWED_SORTS = {
    "due_asc": ("due_date", "-created_at"),
    "due_desc": ("-due_date", "-created_at"),
    "newest": ("-created_at",),
    "oldest": ("created_at",),
    "priority_high": ("priority_rank", "due_date"),
    "priority_low": ("-priority_rank", "due_date"),
    "title_asc": ("title",),
    "title_desc": ("-title",),
    "status": ("status_rank", "due_date"),
}

PRIORITY_RANK = Case(
    When(priority=Task.Priority.HIGH, then=Value(1)),
    When(priority=Task.Priority.MEDIUM, then=Value(2)),
    When(priority=Task.Priority.LOW, then=Value(3)),
    default=Value(4),
    output_field=IntegerField(),
)

STATUS_RANK = Case(
    When(status=Task.Status.PENDING, then=Value(1)),
    When(status=Task.Status.IN_PROGRESS, then=Value(2)),
    When(status=Task.Status.COMPLETED, then=Value(3)),
    default=Value(4),
    output_field=IntegerField(),
)


def _parse_iso_date(value: str):
    """Parse YYYY-MM-DD safely; return None if blank or invalid."""
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def register_view(request):
    """Register a new user account and sign them in."""
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"Welcome to TaskFlow, {user.username}! Your account has been created.",
            )
            return redirect("dashboard")
        messages.error(request, "Please correct the errors highlighted below.")
    else:
        form = RegisterForm()

    return render(request, "auth/register.html", {"form": form})


def login_view(request):
    """Authenticate an existing user with safe redirect handling."""
    if request.user.is_authenticated:
        return redirect("dashboard")

    next_url = request.POST.get("next") or request.GET.get("next") or ""

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect("dashboard")
        messages.error(request, "Invalid username or password. Please try again.")
    else:
        form = LoginForm(request)

    return render(request, "auth/login.html", {"form": form, "next": next_url})


@require_POST
def logout_view(request):
    """Log out the current user via POST for CSRF protection."""
    logout(request)
    messages.info(request, "You have been signed out successfully.")
    return redirect("login")


@login_required
def dashboard_view(request):
    """Render the user dashboard with task counts, progress, and highlights."""
    today = timezone.localdate()
    user_tasks = Task.objects.filter(user=request.user)

    total_tasks = user_tasks.count()
    pending_tasks = user_tasks.filter(status=Task.Status.PENDING).count()
    in_progress_tasks = user_tasks.filter(status=Task.Status.IN_PROGRESS).count()
    completed_tasks = user_tasks.filter(status=Task.Status.COMPLETED).count()
    overdue_qs = user_tasks.filter(due_date__lt=today).exclude(
        status=Task.Status.COMPLETED
    )
    overdue_tasks = overdue_qs.count()
    due_today_tasks = (
        user_tasks.filter(due_date=today).exclude(status=Task.Status.COMPLETED).count()
    )

    completion_rate = round((completed_tasks / total_tasks) * 100) if total_tasks else 0

    # Priority breakdown across all tasks.
    priority_stats = []
    for level, label, color_class in [
        (Task.Priority.HIGH, "High", "bg-danger"),
        (Task.Priority.MEDIUM, "Medium", "bg-warning"),
        (Task.Priority.LOW, "Low", "bg-success"),
    ]:
        count = user_tasks.filter(priority=level).count()
        percent = round((count / total_tasks) * 100) if total_tasks else 0
        priority_stats.append(
            {
                "level": level,
                "label": label,
                "count": count,
                "percent": percent,
                "color_class": color_class,
            }
        )

    upcoming_tasks = (
        user_tasks.filter(due_date__gte=today)
        .exclude(status=Task.Status.COMPLETED)
        .order_by("due_date", "-created_at")[:5]
    )
    overdue_list = overdue_qs.order_by("due_date", "-created_at")[:5]
    recent_tasks = user_tasks.order_by("-created_at")[:5]

    # Friendly time-of-day greeting based on configured TIME_ZONE.
    hour = timezone.localtime().hour
    if hour < 12:
        greeting = "Good morning"
    elif hour < 17:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    context = {
        "greeting": greeting,
        "today": today,
        "total_tasks": total_tasks,
        "pending_tasks": pending_tasks,
        "in_progress_tasks": in_progress_tasks,
        "completed_tasks": completed_tasks,
        "overdue_tasks": overdue_tasks,
        "due_today_tasks": due_today_tasks,
        "completion_rate": completion_rate,
        "priority_stats": priority_stats,
        "upcoming_tasks": upcoming_tasks,
        "overdue_list": overdue_list,
        "recent_tasks": recent_tasks,
        "active_nav": "dashboard",
    }
    return render(request, "tasks/dashboard.html", context)


@login_required
def task_list_view(request):
    """List tasks belonging to the current user with search, filters, sorting, and pagination."""
    today = timezone.localdate()
    tasks = Task.objects.filter(user=request.user).annotate(
        priority_rank=PRIORITY_RANK,
        status_rank=STATUS_RANK,
    )

    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    priority_filter = request.GET.get("priority", "").strip()
    date_preset = request.GET.get("date_filter", "").strip()
    date_from_raw = request.GET.get("date_from", "").strip()
    date_to_raw = request.GET.get("date_to", "").strip()
    sort_by = request.GET.get("sort", "due_asc").strip()

    if search_query:
        tasks = tasks.filter(
            Q(title__icontains=search_query) | Q(description__icontains=search_query)
        )

    valid_statuses = {choice for choice, _ in Task.Status.choices}
    if status_filter == "overdue":
        tasks = tasks.filter(due_date__lt=today).exclude(status=Task.Status.COMPLETED)
    elif status_filter in valid_statuses:
        tasks = tasks.filter(status=status_filter)
    else:
        status_filter = ""

    valid_priorities = {choice for choice, _ in Task.Priority.choices}
    if priority_filter in valid_priorities:
        tasks = tasks.filter(priority=priority_filter)
    else:
        priority_filter = ""

    if date_preset == "today":
        tasks = tasks.filter(due_date=today)
    elif date_preset == "this_week":
        week_end = today + timedelta(days=7)
        tasks = tasks.filter(due_date__range=(today, week_end))
    elif date_preset == "upcoming":
        tasks = tasks.filter(due_date__gte=today).exclude(status=Task.Status.COMPLETED)
    elif date_preset == "overdue":
        tasks = tasks.filter(due_date__lt=today).exclude(status=Task.Status.COMPLETED)
    else:
        date_preset = ""

    date_from = _parse_iso_date(date_from_raw)
    date_to = _parse_iso_date(date_to_raw)
    if date_from_raw and date_from is None:
        messages.warning(request, "Invalid 'From' date format ignored. Use YYYY-MM-DD.")
    if date_to_raw and date_to is None:
        messages.warning(request, "Invalid 'To' date format ignored. Use YYYY-MM-DD.")
    if date_from and date_to and date_to < date_from:
        messages.warning(
            request, "The 'To' date is earlier than the 'From' date; showing empty range."
        )
    if date_from:
        tasks = tasks.filter(due_date__gte=date_from)
    if date_to:
        tasks = tasks.filter(due_date__lte=date_to)

    if sort_by not in ALLOWED_SORTS:
        sort_by = "due_asc"
    tasks = tasks.order_by(*ALLOWED_SORTS[sort_by])

    # Summary stats for the filtered result set
    filtered_count = tasks.count()
    filtered_completed = tasks.filter(status=Task.Status.COMPLETED).count()
    filtered_completion_rate = (
        round((filtered_completed / filtered_count) * 100) if filtered_count else 0
    )

    # Preserve filters across pagination links
    query_params = request.GET.copy()
    query_params.pop("page", None)
    querystring = query_params.urlencode()

    paginator = Paginator(tasks, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    has_active_filters = any(
        [search_query, status_filter, priority_filter, date_preset, date_from, date_to]
    )

    context = {
        "page_obj": page_obj,
        "tasks": page_obj.object_list,
        "search_query": search_query,
        "status_filter": status_filter,
        "priority_filter": priority_filter,
        "date_preset": date_preset,
        "date_from": date_from_raw if date_from else "",
        "date_to": date_to_raw if date_to else "",
        "sort_by": sort_by,
        "filtered_count": filtered_count,
        "filtered_completed": filtered_completed,
        "filtered_completion_rate": filtered_completion_rate,
        "has_active_filters": has_active_filters,
        "querystring": querystring,
        "status_choices": Task.Status.choices,
        "priority_choices": Task.Priority.choices,
        "today": today,
        "active_nav": "overdue" if status_filter == "overdue" else (
            "completed" if status_filter == Task.Status.COMPLETED else "tasks"
        ),
    }
    return render(request, "tasks/task_list.html", context)


@login_required
def task_detail_view(request, pk: int):
    """Display full details of a single task owned by the current user."""
    task = get_object_or_404(Task, pk=pk, user=request.user)
    return render(
        request,
        "tasks/task_detail.html",
        {"task": task, "active_nav": "tasks"},
    )


@login_required
def task_create_view(request):
    """Create a new task for the logged-in user."""
    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.save()
            messages.success(request, f'Task "{task.title}" has been created successfully.')
            return redirect("task_list")
        messages.error(request, "Please fix the errors below before saving the task.")
    else:
        form = TaskForm()

    return render(
        request,
        "tasks/task_form.html",
        {
            "form": form,
            "is_edit": False,
            "page_title": "Add New Task",
            "submit_label": "Create Task",
            "active_nav": "add_task",
        },
    )


@login_required
def task_update_view(request, pk: int):
    """Update an existing task owned by the current user."""
    task = get_object_or_404(Task, pk=pk, user=request.user)

    if request.method == "POST":
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            updated_task = form.save()
            messages.success(
                request, f'Task "{updated_task.title}" has been updated successfully.'
            )
            return redirect("task_detail", pk=updated_task.pk)
        messages.error(request, "Please fix the errors below before saving changes.")
    else:
        form = TaskForm(instance=task)

    return render(
        request,
        "tasks/task_form.html",
        {
            "form": form,
            "task": task,
            "is_edit": True,
            "page_title": "Edit Task",
            "submit_label": "Save Changes",
            "active_nav": "tasks",
        },
    )


@login_required
def task_delete_view(request, pk: int):
    """Confirm and delete a task owned by the current user."""
    task = get_object_or_404(Task, pk=pk, user=request.user)

    if request.method == "POST":
        title = task.title
        task.delete()
        messages.success(request, f'Task "{title}" has been deleted.')
        return redirect("task_list")

    return render(
        request,
        "tasks/task_confirm_delete.html",
        {"task": task, "active_nav": "tasks"},
    )


@login_required
@require_POST
def task_toggle_complete_view(request, pk: int):
    """Quickly toggle a task between Completed and Pending."""
    task = get_object_or_404(Task, pk=pk, user=request.user)
    if task.status == Task.Status.COMPLETED:
        task.status = Task.Status.PENDING
        messages.info(request, f'Task "{task.title}" reopened as Pending.')
    else:
        task.status = Task.Status.COMPLETED
        messages.success(request, f'Task "{task.title}" marked as Completed!')
    task.save()

    next_url = request.POST.get("next") or reverse("task_list")
    if not url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        next_url = reverse("task_list")
    return redirect(next_url)
