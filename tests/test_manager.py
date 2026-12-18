"""Tests for manager behavior and on-disk persistence."""

import tempfile
import unittest
from pathlib import Path

from utils.manager import ProjectManager, TrackerError
from utils.storage import DataStoreError


class ProjectManagerTests(unittest.TestCase):
    """Exercise the core relationship, uniqueness, and persistence rules."""

    def setUp(self):
        """Create an isolated data directory for each test."""
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.data_path = Path(self.temporary_directory.name)
        self.manager = ProjectManager(self.data_path)
        self.owner = self.manager.add_user("Alex", "alex@example.com")
        self.contributor = self.manager.add_user("Sam", "sam@example.com")
        self.project = self.manager.add_project("Alex", "CLI Tool", "A test project")

    def tearDown(self):
        """Remove the isolated data directory."""
        self.temporary_directory.cleanup()

    def test_task_assignment_adds_project_contributor(self):
        """Task assignees are visible through a project's contributor list."""
        task = self.manager.add_task("CLI Tool", "Implement command", "Sam")
        self.assertEqual(task.assigned_to, self.contributor.id)
        self.assertIn(self.contributor.id, self.manager.get_project("CLI Tool").contributor_ids)
        self.assertEqual(self.manager.list_projects("Sam"), [self.project])

    def test_reload_preserves_relationships_and_completion(self):
        """A newly loaded manager sees saved users, projects, and task status."""
        task = self.manager.add_task("CLI Tool", "Write tests", "Sam")
        self.manager.complete_task(task.id)
        reloaded = ProjectManager(self.data_path)
        self.assertEqual(reloaded.get_task(task.id).status, "done")
        self.assertEqual(reloaded.get_project("CLI Tool").owner_id, self.owner.id)

    def test_duplicate_email_is_rejected(self):
        """The manager prevents case-insensitive duplicate email addresses."""
        with self.assertRaises(TrackerError):
            self.manager.add_user("Another Alex", "ALEX@example.com")

    def test_project_search_is_case_insensitive(self):
        """Text search matches case-insensitively across project metadata."""
        self.assertEqual(self.manager.list_projects(query="cli"), [self.project])

    def test_malformed_json_reports_actionable_error(self):
        """Malformed persisted data is never silently overwritten."""
        (self.data_path / "users.json").write_text("{nope", encoding="utf-8")
        with self.assertRaisesRegex(DataStoreError, "invalid JSON"):
            ProjectManager(self.data_path)

    def test_ambiguous_names_require_an_id(self):
        """Duplicate display names cannot accidentally resolve to the wrong user."""
        self.manager.add_user("Alex", "alex2@example.com")
        with self.assertRaisesRegex(TrackerError, "multiple users"):
            self.manager.get_user("Alex")

    def test_failed_project_edit_does_not_partially_mutate(self):
        """Invalid project fields leave the in-memory object unchanged."""
        with self.assertRaises(ValueError):
            self.manager.edit_project("CLI Tool", title="Changed", due_date="not-a-date")
        self.assertEqual(self.project.title, "CLI Tool")

    def test_failed_task_edit_does_not_partially_mutate(self):
        """An invalid assignee cannot leave a task title half-updated."""
        task = self.manager.add_task("CLI Tool", "Original")
        with self.assertRaises(TrackerError):
            self.manager.edit_task(task.id, title="Changed", assigned_to="Missing")
        self.assertEqual(task.title, "Original")


if __name__ == "__main__":
    unittest.main()
