"""Project model with owner and contributor relationships."""

from __future__ import annotations

from datetime import date
from uuid import uuid4


class Project:
    """Represent a project owned by one user and visible to contributors."""

    _id_counter = 0

    def __init__(
        self,
        title: str,
        description: str,
        owner_id: str,
        due_date: str | None = None,
        contributor_ids: list[str] | None = None,
        project_id: str | None = None,
    ) -> None:
        """Initialize a project and validate its fields."""
        self.id = project_id or self._new_id()
        self.title = title
        self.description = description
        self.owner_id = owner_id.strip() if isinstance(owner_id, str) else ""
        if not self.owner_id:
            raise ValueError("Project owner is required.")
        self.due_date = due_date
        self.contributor_ids = contributor_ids or []

    @classmethod
    def _new_id(cls) -> str:
        """Return a unique project identifier."""
        cls._id_counter += 1
        return f"prj_{uuid4().hex[:10]}"

    @property
    def title(self) -> str:
        """Return the project title."""
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        """Set a non-empty project title."""
        cleaned = value.strip() if isinstance(value, str) else ""
        if not cleaned:
            raise ValueError("Project title must not be empty.")
        self._title = cleaned

    @property
    def description(self) -> str:
        """Return the project description."""
        return self._description

    @description.setter
    def description(self, value: str) -> None:
        """Set the project description."""
        if not isinstance(value, str):
            raise ValueError("Project description must be text.")
        self._description = value.strip()

    @property
    def due_date(self) -> str | None:
        """Return the optional ISO-format project due date."""
        return self._due_date

    @due_date.setter
    def due_date(self, value: str | None) -> None:
        """Set a valid YYYY-MM-DD date, or clear the due date."""
        cleaned = value.strip() if isinstance(value, str) else value
        if cleaned in (None, ""):
            self._due_date = None
            return
        try:
            date.fromisoformat(cleaned)
        except (TypeError, ValueError) as exc:
            raise ValueError("Due date must use YYYY-MM-DD format.") from exc
        self._due_date = cleaned

    @property
    def contributor_ids(self) -> list[str]:
        """Return a copy of contributor IDs to prevent external mutation."""
        return self._contributor_ids.copy()

    @contributor_ids.setter
    def contributor_ids(self, values: list[str]) -> None:
        """Set deduplicated contributor IDs."""
        if not isinstance(values, list) or not all(isinstance(item, str) for item in values):
            raise ValueError("Contributors must be a list of user IDs.")
        self._contributor_ids = list(dict.fromkeys(item.strip() for item in values if item.strip()))

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "Project":
        """Create a project from a JSON-compatible dictionary."""
        return cls(
            title=str(data["title"]),
            description=str(data.get("description", "")),
            owner_id=str(data["owner_id"]),
            due_date=data.get("due_date") if isinstance(data.get("due_date"), str) else None,
            contributor_ids=list(data.get("contributor_ids", [])),
            project_id=str(data["id"]),
        )

    def to_dict(self) -> dict[str, object]:
        """Serialize the project for JSON persistence."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "owner_id": self.owner_id,
            "due_date": self.due_date,
            "contributor_ids": self.contributor_ids,
        }

    def __str__(self) -> str:
        """Return a readable project summary."""
        due = self.due_date or "no due date"
        return f"{self.title} ({self.id}) — owner {self.owner_id}, due {due}"

    def __repr__(self) -> str:
        """Return an unambiguous developer representation."""
        return f"Project(id={self.id!r}, title={self.title!r}, owner_id={self.owner_id!r})"
