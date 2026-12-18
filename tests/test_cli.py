"""CLI-level tests for output, command parsing, and error handling."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import main


class CliTests(unittest.TestCase):
    """Verify the CLI's externally observable behavior with isolated storage."""

    def setUp(self):
        """Create a temporary data directory for CLI invocation tests."""
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.data_path = Path(self.temporary_directory.name)

    def tearDown(self):
        """Clean up test data after each invocation."""
        self.temporary_directory.cleanup()

    def invoke(self, *arguments):
        """Call the CLI while capturing stdout and stderr like a user session."""
        stdout = io.StringIO()
        stderr = io.StringIO()
        with patch("sys.stdout", stdout), patch("sys.stderr", stderr):
            code = main.main(["--data-dir", str(self.data_path), *arguments])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_cli_creates_and_lists_project_flow(self):
        """Subcommands share persistent state and print useful summaries."""
        code, output, _ = self.invoke("add-user", "--name", "Alex", "--email", "alex@example.com")
        self.assertEqual(code, 0)
        self.assertIn("Created user", output)
        code, output, _ = self.invoke("add-project", "--user", "Alex", "--title", "CLI Tool")
        self.assertEqual(code, 0)
        self.assertIn("CLI Tool", output)
        code, output, _ = self.invoke("add-task", "--project", "CLI Tool", "--title", "Implement add-task")
        self.assertEqual(code, 0)
        self.assertIn("Implement add-task", output)
        code, output, _ = self.invoke("list-projects", "--user", "Alex")
        self.assertEqual(code, 0)
        self.assertIn("CLI Tool", output)

    def test_cli_reports_domain_errors_to_stderr(self):
        """Invalid operations return a nonzero code and a concise error."""
        code, output, error = self.invoke("add-project", "--user", "Missing", "--title", "Nope")
        self.assertEqual(code, 2)
        self.assertEqual(output, "")
        self.assertIn("No user matches", error)

    def test_complete_task_command_marks_task_done(self):
        """The completion command persists the terminal task status."""
        self.invoke("add-user", "--name", "Alex", "--email", "alex@example.com")
        self.invoke("add-project", "--user", "Alex", "--title", "CLI Tool")
        self.invoke("add-task", "--project", "CLI Tool", "--title", "Ship")
        code, output, _ = self.invoke("complete-task", "--task", "Ship")
        self.assertEqual(code, 0)
        self.assertIn("done", output)


if __name__ == "__main__":
    unittest.main()
