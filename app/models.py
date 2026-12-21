"""
Database models for the Task Management Web Application.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Task(models.Model):
    """Represents a single user-owned task."""

    class Priority(models.TextChoices):
        HIGH = "High", "High"
        MEDIUM = "Medium", "Medium"
        LOW = "Low", "Low"

    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        IN_PROGRESS = "In Progress", "In Progress"
        COMPLETED = "Completed", "Completed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    start_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["due_date", "-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["user", "due_date"]),
            models.Index(fields=["user", "priority"]),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.user.username})"

    def clean(self) -> None:
        super().clean()
        if self.start_date and self.due_date and self.due_date < self.start_date:
            raise ValidationError(
                {"due_date": "Due date cannot be earlier than the start date."}
            )

    def save(self, *args, **kwargs) -> None:
        # Automatically maintain completed_at for completion tracking.
        if self.status == self.Status.COMPLETED:
            if self.completed_at is None:
                self.completed_at = timezone.now()
        else:
            self.completed_at = None
        super().save(*args, **kwargs)

    @property
    def is_overdue(self) -> bool:
        """True if the task is not completed and its due date has passed."""
        return (
            self.status != self.Status.COMPLETED
            and self.due_date < timezone.localdate()
        )

    @property
    def is_due_today(self) -> bool:
        """True if the task is not completed and is due today."""
        return (
            self.status != self.Status.COMPLETED
            and self.due_date == timezone.localdate()
        )

    @property
    def days_remaining(self) -> int:
        """Days until due date (negative when past due)."""
        return (self.due_date - timezone.localdate()).days

    @property
    def priority_badge_class(self) -> str:
        """CSS modifier class for the task priority badge."""
        return {
            self.Priority.HIGH: "badge-priority-high",
            self.Priority.MEDIUM: "badge-priority-medium",
            self.Priority.LOW: "badge-priority-low",
        }.get(self.priority, "badge-priority-medium")

    @property
    def status_badge_class(self) -> str:
        """CSS modifier class for the task status badge."""
        if self.is_overdue:
            return "badge-status-overdue"
        return {
            self.Status.PENDING: "badge-status-pending",
            self.Status.IN_PROGRESS: "badge-status-progress",
            self.Status.COMPLETED: "badge-status-completed",
        }.get(self.status, "badge-status-pending")
