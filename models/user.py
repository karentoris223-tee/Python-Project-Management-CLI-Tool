"""User model and validation helpers."""

from __future__ import annotations

from uuid import uuid4


class User:
    """Represent a person who owns projects or contributes to tasks."""

    _id_counter = 0

    def __init__(self, name: str, email: str, user_id: str | None = None) -> None:
        """Initialize a user after validating their name and email."""
        self.id = user_id or self._new_id()
        self.name = name
        self.email = email

    @classmethod
    def _new_id(cls) -> str:
        """Return a unique, readable user identifier."""
        cls._id_counter += 1
        return f"usr_{uuid4().hex[:10]}"

    @property
    def name(self) -> str:
        """Return the user's display name."""
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        """Set a non-empty display name."""
        cleaned = value.strip() if isinstance(value, str) else ""
        if not cleaned:
            raise ValueError("User name must not be empty.")
        self._name = cleaned

    @property
    def email(self) -> str:
        """Return the user's email address."""
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        """Set a syntactically plausible email address."""
        cleaned = value.strip().lower() if isinstance(value, str) else ""
        if cleaned.count("@") != 1 or "." not in cleaned.rsplit("@", 1)[-1]:
            raise ValueError("A valid email address is required.")
        self._email = cleaned

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "User":
        """Create a user from a JSON-compatible dictionary."""
        return cls(str(data["name"]), str(data["email"]), str(data["id"]))

    def to_dict(self) -> dict[str, str]:
        """Serialize the user for JSON persistence."""
        return {"id": self.id, "name": self.name, "email": self.email}

    def __str__(self) -> str:
        """Return a readable user summary."""
        return f"{self.name} <{self.email}> ({self.id})"

    def __repr__(self) -> str:
        """Return an unambiguous developer representation."""
        return f"User(id={self.id!r}, name={self.name!r}, email={self.email!r})"
