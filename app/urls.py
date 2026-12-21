"""
URL routes for the Task Management application.
"""

from django.urls import path

from . import views

urlpatterns = [
    # Authentication
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    # Dashboard
    path("", views.dashboard_view, name="dashboard"),
    # Task CRUD & Tracking
    path("tasks/", views.task_list_view, name="task_list"),
    path("tasks/add/", views.task_create_view, name="task_create"),
    path("tasks/<int:pk>/", views.task_detail_view, name="task_detail"),
    path("tasks/<int:pk>/edit/", views.task_update_view, name="task_update"),
    path("tasks/<int:pk>/delete/", views.task_delete_view, name="task_delete"),
    path(
        "tasks/<int:pk>/toggle-complete/",
        views.task_toggle_complete_view,
        name="task_toggle_complete",
    ),
]
