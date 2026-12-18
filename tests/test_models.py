"""Unit tests for model validation and serialization."""

import unittest

from models import Project, Task, User


class ModelTests(unittest.TestCase):
    """Verify model encapsulation, validation, and round-trip serialization."""

    def test_user_normalizes_email_and_rejects_blank_name(self):
        """User setters normalize valid input and reject invalid values."""
        user = User(" Alex ", "ALEX@EXAMPLE.COM")
        self.assertEqual(user.name, "Alex")
        self.assertEqual(user.email, "alex@example.com")
        with self.assertRaises(ValueError):
            user.name = "  "

    def test_project_validates_date_and_copies_contributors(self):
        """Project contributor access does not leak mutable internal state."""
        project = Project("Tracker", "Description", "usr_1", "2027-01-30", ["usr_2"])
        contributors = project.contributor_ids
        contributors.append("usr_3")
        self.assertEqual(project.contributor_ids, ["usr_2"])
        with self.assertRaises(ValueError):
            project.due_date = "30-01-2027"
        self.assertEqual(Project.from_dict(project.to_dict()).title, "Tracker")

    def test_task_status_is_restricted(self):
        """Tasks accept only the documented lifecycle status values."""
        task = Task("Ship feature", "prj_1")
        self.assertEqual(task.status, "todo")
        task.status = "done"
        self.assertEqual(Task.from_dict(task.to_dict()).status, "done")
        with self.assertRaises(ValueError):
            task.status = "finished"


if __name__ == "__main__":
    unittest.main()
