"""Task model and status validation."""

from __future__ import annotations

from uuid import uuid4


class Task:
    """Represent work tracked under a project and optionally assigned to a user."""

    STATUSES = ("todo", "in_progress", "done")
    _id_counter = 0

    def __init__(
        self,
        title: str,
        project_id: str,
        assigned_to: str | None = None,
        status: str = "todo",
        task_id: str | None = None,
    ) -> None:
        """Initialize a task with validated title, project, assignee, and status."""
        self.id = task_id or self._new_id()
        self.title = title
        self.project_id = project_id.strip() if isinstance(project_id, str) else ""
        if not self.project_id:
            raise ValueError("Task project is required.")
        self.assigned_to = assigned_to
        self.status = status

    @classmethod
    def _new_id(cls) -> str:
        """Return a unique task identifier."""
        cls._id_counter += 1
        return f"tsk_{uuid4().hex[:10]}"

    @property
    def title(self) -> str:
        """Return the task title."""
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        """Set a non-empty task title."""
        cleaned = value.strip() if isinstance(value, str) else ""
        if not cleaned:
            raise ValueError("Task title must not be empty.")
        self._title = cleaned

    @property
    def assigned_to(self) -> str | None:
        """Return the optional assignee's user ID."""
        return self._assigned_to

    @assigned_to.setter
    def assigned_to(self, value: str | None) -> None:
        """Set an assignee ID or clear the assignment."""
        if value is not None and not isinstance(value, str):
            raise ValueError("Task assignee must be a user ID or None.")
        cleaned = value.strip() if isinstance(value, str) else value
        self._assigned_to = cleaned or None

    @property
    def status(self) -> str:
        """Return the task status."""
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        """Set a supported task status."""
        cleaned = value.strip().lower() if isinstance(value, str) else ""
        if cleaned not in self.STATUSES:
            raise ValueError(f"Status must be one of: {', '.join(self.STATUSES)}.")
        self._status = cleaned

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "Task":
        """Create a task from a JSON-compatible dictionary."""
        assigned_to = data.get("assigned_to")
        return cls(
            title=str(data["title"]),
            project_id=str(data["project_id"]),
            assigned_to=str(assigned_to) if assigned_to else None,
            status=str(data.get("status", "todo")),
            task_id=str(data["id"]),
        )

    def to_dict(self) -> dict[str, str | None]:
        """Serialize the task for JSON persistence."""
        return {
            "id": self.id,
            "title": self.title,
            "project_id": self.project_id,
            "assigned_to": self.assigned_to,
            "status": self.status,
        }

    def __str__(self) -> str:
        """Return a readable task summary."""
        assignee = self.assigned_to or "unassigned"
        return f"{self.title} ({self.id}) — {self.status}, assigned to {assignee}"

    def __repr__(self) -> str:
        """Return an unambiguous developer representation."""
        return f"Task(id={self.id!r}, title={self.title!r}, status={self.status!r})"
