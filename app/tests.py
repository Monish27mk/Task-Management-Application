"""
Automated test suite covering authentication, user isolation, CRUD,
dashboard stats, filtering, sorting, and validation.
"""

from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Task


class TaskManagementTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.user_a = User.objects.create_user(
            username="alice",
            email="alice@example.com",
            password="StrongPassword!123",
        )
        self.user_b = User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="StrongPassword!456",
        )

        self.task_overdue = Task.objects.create(
            user=self.user_a,
            title="Submit Expense Report",
            description="Upload receipts for Q4",
            start_date=self.today - timedelta(days=5),
            due_date=self.today - timedelta(days=1),
            priority=Task.Priority.HIGH,
            status=Task.Status.PENDING,
        )
        self.task_in_progress = Task.objects.create(
            user=self.user_a,
            title="Build REST API",
            description="Implement auth endpoints",
            start_date=self.today,
            due_date=self.today + timedelta(days=3),
            priority=Task.Priority.MEDIUM,
            status=Task.Status.IN_PROGRESS,
        )
        self.task_completed = Task.objects.create(
            user=self.user_a,
            title="Setup Repository",
            description="Initialize Git and README",
            start_date=self.today - timedelta(days=3),
            due_date=self.today - timedelta(days=2),
            priority=Task.Priority.LOW,
            status=Task.Status.COMPLETED,
        )
        self.other_user_task = Task.objects.create(
            user=self.user_b,
            title="Bob Secret Task",
            description="Private to Bob",
            start_date=self.today,
            due_date=self.today + timedelta(days=1),
            priority=Task.Priority.HIGH,
            status=Task.Status.PENDING,
        )

    def test_unauthenticated_redirects_to_login(self):
        for url_name in ("dashboard", "task_list", "task_create"):
            response = self.client.get(reverse(url_name))
            self.assertRedirects(
                response, f"{reverse('login')}?next={reverse(url_name)}"
            )

    def test_register_and_password_validation(self):
        bad_resp = self.client.post(
            reverse("register"),
            {
                "username": "charlie",
                "email": "charlie@example.com",
                "password1": "12345",
                "password2": "12345",
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertFalse(User.objects.filter(username="charlie").exists())

        good_resp = self.client.post(
            reverse("register"),
            {
                "username": "charlie",
                "first_name": "Charlie",
                "last_name": "Dev",
                "email": "charlie@example.com",
                "password1": "ComplexPass!987",
                "password2": "ComplexPass!987",
            },
        )
        self.assertRedirects(good_resp, reverse("dashboard"))
        self.assertTrue(User.objects.filter(username="charlie").exists())

    def test_login_and_logout_flow(self):
        resp = self.client.post(
            reverse("login"),
            {"username": "alice", "password": "StrongPassword!123"},
        )
        self.assertRedirects(resp, reverse("dashboard"))

        logout_resp = self.client.post(reverse("logout"))
        self.assertRedirects(logout_resp, reverse("login"))

        after_resp = self.client.get(reverse("dashboard"))
        self.assertEqual(after_resp.status_code, 302)

    def test_dashboard_metrics_scoped_to_user(self):
        self.client.force_login(self.user_a)
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["total_tasks"], 3)
        self.assertEqual(resp.context["pending_tasks"], 1)
        self.assertEqual(resp.context["in_progress_tasks"], 1)
        self.assertEqual(resp.context["completed_tasks"], 1)
        self.assertEqual(resp.context["overdue_tasks"], 1)
        self.assertEqual(resp.context["completion_rate"], 33)
        self.assertNotContains(resp, "Bob Secret Task")

    def test_user_isolation_blocks_other_users_tasks(self):
        self.client.force_login(self.user_a)
        pk = self.other_user_task.pk

        self.assertEqual(self.client.get(reverse("task_detail", args=[pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("task_update", args=[pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("task_delete", args=[pk])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("task_toggle_complete", args=[pk])).status_code, 404
        )
        self.assertTrue(Task.objects.filter(pk=pk).exists())

    def test_task_crud_lifecycle(self):
        self.client.force_login(self.user_a)

        # Create
        create_resp = self.client.post(
            reverse("task_create"),
            {
                "title": "Write Unit Tests",
                "description": "Cover CRUD and auth",
                "start_date": self.today.isoformat(),
                "due_date": (self.today + timedelta(days=2)).isoformat(),
                "priority": Task.Priority.HIGH,
                "status": Task.Status.PENDING,
            },
        )
        self.assertRedirects(create_resp, reverse("task_list"))
        created = Task.objects.get(user=self.user_a, title="Write Unit Tests")

        # Update
        update_resp = self.client.post(
            reverse("task_update", args=[created.pk]),
            {
                "title": "Write Comprehensive Unit Tests",
                "description": "Cover CRUD, auth, and filters",
                "start_date": self.today.isoformat(),
                "due_date": (self.today + timedelta(days=4)).isoformat(),
                "priority": Task.Priority.MEDIUM,
                "status": Task.Status.IN_PROGRESS,
            },
        )
        self.assertRedirects(update_resp, reverse("task_detail", args=[created.pk]))
        created.refresh_from_db()
        self.assertEqual(created.title, "Write Comprehensive Unit Tests")
        self.assertEqual(created.status, Task.Status.IN_PROGRESS)
        self.assertIsNone(created.completed_at)

        # Toggle complete
        toggle_resp = self.client.post(reverse("task_toggle_complete", args=[created.pk]))
        self.assertRedirects(toggle_resp, reverse("task_list"))
        created.refresh_from_db()
        self.assertEqual(created.status, Task.Status.COMPLETED)
        self.assertIsNotNone(created.completed_at)

        # Delete
        delete_resp = self.client.post(reverse("task_delete", args=[created.pk]))
        self.assertRedirects(delete_resp, reverse("task_list"))
        self.assertFalse(Task.objects.filter(pk=created.pk).exists())

    def test_due_date_before_start_date_validation(self):
        self.client.force_login(self.user_a)
        resp = self.client.post(
            reverse("task_create"),
            {
                "title": "Invalid Dates Task",
                "description": "Should fail validation",
                "start_date": self.today.isoformat(),
                "due_date": (self.today - timedelta(days=1)).isoformat(),
                "priority": Task.Priority.LOW,
                "status": Task.Status.PENDING,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Due date cannot be earlier than the start date.")
        self.assertFalse(Task.objects.filter(title="Invalid Dates Task").exists())

    def test_search_filter_and_sort(self):
        self.client.force_login(self.user_a)

        # Search
        resp = self.client.get(reverse("task_list"), {"q": "REST API"})
        self.assertContains(resp, "Build REST API")
        self.assertNotContains(resp, "Submit Expense Report")

        # Status filter = overdue
        resp_overdue = self.client.get(reverse("task_list"), {"status": "overdue"})
        self.assertContains(resp_overdue, "Submit Expense Report")
        self.assertNotContains(resp_overdue, "Setup Repository")

        # Priority filter
        resp_high = self.client.get(reverse("task_list"), {"priority": "High"})
        self.assertEqual(len(resp_high.context["tasks"]), 1)
        self.assertEqual(resp_high.context["tasks"][0], self.task_overdue)

        # Sort by priority high -> low
        resp_sort = self.client.get(reverse("task_list"), {"sort": "priority_high"})
        titles = [t.title for t in resp_sort.context["tasks"]]
        self.assertEqual(
            titles,
            ["Submit Expense Report", "Build REST API", "Setup Repository"],
        )

        # Date preset = upcoming
        resp_upcoming = self.client.get(reverse("task_list"), {"date_filter": "upcoming"})
        self.assertEqual(len(resp_upcoming.context["tasks"]), 1)
        self.assertEqual(resp_upcoming.context["tasks"][0], self.task_in_progress)
