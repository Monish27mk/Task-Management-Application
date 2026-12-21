"""
Django admin configuration for the Task model.
"""

from django.contrib import admin

from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "priority", "status", "start_date", "due_date", "created_at")
    list_filter = ("status", "priority", "due_date", "start_date")
    search_fields = ("title", "description", "user__username", "user__email")
    date_hierarchy = "due_date"
    ordering = ("due_date", "-created_at")
    readonly_fields = ("completed_at", "created_at", "updated_at")
