"""Business logic for users, projects, tasks, and their relationships."""

from __future__ import annotations

from pathlib import Path

from models import Project, Task, User
from utils.storage import DataStoreError, JsonStore


class TrackerError(Exception):
    """Raised when a tracker operation violates a domain rule."""


class ProjectManager:
    """Coordinate validated domain objects and persistent JSON collections."""

    def __init__(self, data_dir: str | Path = "data") -> None:
        """Load persisted records and validate their stored relationships."""
        self.store = JsonStore(data_dir)
        self._users = self._load("users", User)
        self._projects = self._load("projects", Project)
        self._tasks = self._load("tasks", Task)
        self._validate_relationships()

    def _load(self, collection: str, model: type) -> dict[str, object]:
        """Load model instances indexed by ID, with actionable corrupt-record errors."""
        instances: dict[str, object] = {}
        for index, record in enumerate(self.store.load(collection), start=1):
            try:
                instance = model.from_dict(record)
                if instance.id in instances:
                    raise ValueError(f"duplicate ID {instance.id}")
                instances[instance.id] = instance
            except (KeyError, TypeError, ValueError) as exc:
                raise DataStoreError(
                    f"Invalid record #{index} in {collection}.json: {exc}"
                ) from exc
        return instances

    def _validate_relationships(self) -> None:
        """Reject stored references to users or projects that do not exist."""
        user_ids = set(self._users)
        project_ids = set(self._projects)
        for project in self._projects.values():
            if project.owner_id not in user_ids:
                raise DataStoreError(f"Project {project.id} references a missing owner.")
            if not set(project.contributor_ids).issubset(user_ids):
                raise DataStoreError(f"Project {project.id} references a missing contributor.")
        for task in self._tasks.values():
            if task.project_id not in project_ids:
                raise DataStoreError(f"Task {task.id} references a missing project.")
            if task.assigned_to and task.assigned_to not in user_ids:
                raise DataStoreError(f"Task {task.id} references a missing assignee.")

    def _save(self, collection: str) -> None:
        """Persist one current collection to disk."""
        mapping = getattr(self, f"_{collection}")
        self.store.save(collection, [item.to_dict() for item in mapping.values()])

    @classmethod
    def _matches(cls, reference: str, *values: str) -> bool:
        """Compare a user-supplied reference to IDs or labels case-insensitively."""
        target = reference.strip().casefold()
        return any(value.casefold() == target for value in values)

    def get_user(self, reference: str) -> User:
        """Find one user by ID, exact name, or email, rejecting ambiguous names."""
        matches = [
            user for user in self._users.values()
            if self._matches(reference, user.id, user.name, user.email)
        ]
        if not matches:
            raise TrackerError(f"No user matches '{reference}'.")
        if len(matches) > 1:
            raise TrackerError(f"'{reference}' matches multiple users; use a user ID or email.")
        return matches[0]

    def get_project(self, reference: str, user: str | None = None) -> Project:
        """Find a project by ID or title, optionally restricting it to a user."""
        user_id = self.get_user(user).id if user else None
        matches = [
            project for project in self._projects.values()
            if self._matches(reference, project.id, project.title)
            and (user_id is None or user_id in (project.owner_id, *project.contributor_ids))
        ]
        if not matches:
            raise TrackerError(f"No project matches '{reference}'.")
        if len(matches) > 1:
            raise TrackerError(f"'{reference}' matches multiple projects; use a project ID.")
        return matches[0]

    def get_task(self, reference: str, project: str | None = None) -> Task:
        """Find a task by ID or title, optionally scoped to a project."""
        project_id = self.get_project(project).id if project else None
        matches = [
            task for task in self._tasks.values()
            if self._matches(reference, task.id, task.title)
            and (project_id is None or task.project_id == project_id)
        ]
        if not matches:
            raise TrackerError(f"No task matches '{reference}'.")
        if len(matches) > 1:
            raise TrackerError(f"'{reference}' matches multiple tasks; use a task ID.")
        return matches[0]

    def list_users(self) -> list[User]:
        """Return users in stable creation order."""
        return list(self._users.values())

    def list_projects(self, user: str | None = None, query: str | None = None) -> list[Project]:
        """Return projects, filtered by an owner's/contributor's reference or text query."""
        user_id = self.get_user(user).id if user else None
        normalized_query = query.casefold().strip() if query else None
        return [
            project for project in self._projects.values()
            if (user_id is None or user_id in (project.owner_id, *project.contributor_ids))
            and (
                normalized_query is None
                or normalized_query in project.title.casefold()
                or normalized_query in project.description.casefold()
            )
        ]

    def list_tasks(self, project: str | None = None) -> list[Task]:
        """Return tasks, optionally limited to a project ID or title."""
        project_id = self.get_project(project).id if project else None
        return [task for task in self._tasks.values() if project_id is None or task.project_id == project_id]

    def add_user(self, name: str, email: str) -> User:
        """Create and persist a user, enforcing unique email addresses."""
        candidate = User(name, email)
        if any(user.email == candidate.email for user in self._users.values()):
            raise TrackerError(f"A user with email '{candidate.email}' already exists.")
        self._users[candidate.id] = candidate
        self._save("users")
        return candidate

    def edit_user(self, reference: str, name: str | None = None, email: str | None = None) -> User:
        """Update a user's name and/or email while preserving their relationships."""
        user = self.get_user(reference)
        if name is None and email is None:
            raise TrackerError("Provide --name or --email to edit a user.")
        new_name = name if name is not None else user.name
        new_email = email if email is not None else user.email
        candidate = User(new_name, new_email, user.id)
        if any(other.id != user.id and other.email == candidate.email for other in self._users.values()):
            raise TrackerError(f"A user with email '{candidate.email}' already exists.")
        user.name = candidate.name
        user.email = candidate.email
        self._save("users")
        return user

    def add_project(
        self,
        user: str,
        title: str,
        description: str = "",
        due_date: str | None = None,
        contributors: list[str] | None = None,
    ) -> Project:
        """Create a project for its owner and persist optional contributors."""
        owner = self.get_user(user)
        contributor_ids = [self.get_user(item).id for item in contributors or []]
        if owner.id in contributor_ids:
            contributor_ids.remove(owner.id)
        project = Project(title, description, owner.id, due_date, contributor_ids)
        self._projects[project.id] = project
        self._save("projects")
        return project

    def edit_project(
        self,
        reference: str,
        *,
        title: str | None = None,
        description: str | None = None,
        due_date: str | None = None,
        clear_due_date: bool = False,
        add_contributors: list[str] | None = None,
        remove_contributors: list[str] | None = None,
    ) -> Project:
        """Update project metadata and contributor relationships."""
        project = self.get_project(reference)
        changes = any(value is not None for value in (title, description, due_date))
        changes = changes or clear_due_date or bool(add_contributors) or bool(remove_contributors)
        if not changes:
            raise TrackerError("Provide at least one project field or contributor change.")
        if clear_due_date and due_date is not None:
            raise TrackerError("Use either --due-date or --clear-due-date, not both.")
        contributors = set(project.contributor_ids)
        contributors.update(self.get_user(item).id for item in add_contributors or [])
        contributors.difference_update(self.get_user(item).id for item in remove_contributors or [])
        contributors.discard(project.owner_id)
        candidate = Project(
            title=title if title is not None else project.title,
            description=description if description is not None else project.description,
            owner_id=project.owner_id,
            due_date=None if clear_due_date else (due_date if due_date is not None else project.due_date),
            contributor_ids=sorted(contributors),
            project_id=project.id,
        )
        project.title = candidate.title
        project.description = candidate.description
        project.due_date = candidate.due_date
        project.contributor_ids = candidate.contributor_ids
        self._save("projects")
        return project

    def add_task(self, project: str, title: str, assigned_to: str | None = None) -> Task:
        """Create a task under a project and optionally assign it to a user."""
        parent = self.get_project(project)
        assignee = self.get_user(assigned_to) if assigned_to else None
        task = Task(title, parent.id, assignee.id if assignee else None)
        self._tasks[task.id] = task
        if assignee and assignee.id not in parent.contributor_ids and assignee.id != parent.owner_id:
            parent.contributor_ids = [*parent.contributor_ids, assignee.id]
            self._save("projects")
        self._save("tasks")
        return task

    def edit_task(
        self,
        reference: str,
        *,
        title: str | None = None,
        assigned_to: str | None = None,
        unassign: bool = False,
    ) -> Task:
        """Update a task title or assignee and synchronize project contributors."""
        task = self.get_task(reference)
        if title is None and assigned_to is None and not unassign:
            raise TrackerError("Provide --title, --assigned-to, or --unassign to edit a task.")
        if unassign and assigned_to is not None:
            raise TrackerError("Use either --assigned-to or --unassign, not both.")
        assignee_id = None if unassign else task.assigned_to
        if assigned_to is not None:
            assignee_id = self.get_user(assigned_to).id
        candidate = Task(
            title=title if title is not None else task.title,
            project_id=task.project_id,
            assigned_to=assignee_id,
            status=task.status,
            task_id=task.id,
        )
        task.title = candidate.title
        task.assigned_to = candidate.assigned_to
        parent = self._projects[task.project_id]
        if task.assigned_to and task.assigned_to != parent.owner_id:
            parent.contributor_ids = [*parent.contributor_ids, task.assigned_to]
            self._save("projects")
        self._save("tasks")
        return task

    def complete_task(self, reference: str, project: str | None = None) -> Task:
        """Mark a task done and persist the updated task collection."""
        task = self.get_task(reference, project)
        task.status = "done"
        self._save("tasks")
        return task
