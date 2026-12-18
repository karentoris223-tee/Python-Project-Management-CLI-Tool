"""Command-line interface for the local developer project tracker."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from models import Project, Task, User
from utils.formatting import print_table
from utils.manager import ProjectManager, TrackerError
from utils.storage import DataStoreError

LOGGER = logging.getLogger("project_tracker")


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser and all supported tracker subcommands."""
    parser = argparse.ArgumentParser(
        prog="project-tracker",
        description="Manage users, projects, and tasks stored in local JSON files.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--data-dir", type=Path, default=Path("data"),
        help="directory containing users.json, projects.json, and tasks.json",
    )
    parser.add_argument("--verbose", action="store_true", help="show diagnostic logging")
    commands = parser.add_subparsers(dest="command", required=True)

    add_user = commands.add_parser("add-user", help="create a user")
    add_user.add_argument("--name", required=True, help="display name")
    add_user.add_argument("--email", required=True, help="unique email address")

    commands.add_parser("list-users", help="list all users")
    edit_user = commands.add_parser("edit-user", help="edit a user's name or email")
    edit_user.add_argument("--user", required=True, help="user ID, exact name, or email")
    edit_user.add_argument("--name", help="new display name")
    edit_user.add_argument("--email", help="new email address")

    add_project = commands.add_parser("add-project", help="create a project for a user")
    add_project.add_argument("--user", required=True, help="owner ID, exact name, or email")
    add_project.add_argument("--title", required=True, help="project title")
    add_project.add_argument("--description", default="", help="project description")
    add_project.add_argument("--due-date", help="due date in YYYY-MM-DD format")
    add_project.add_argument(
        "--contributor", action="append", default=[],
        help="contributor ID, exact name, or email; may be supplied more than once",
    )

    list_projects = commands.add_parser("list-projects", help="list projects, optionally by user")
    list_projects.add_argument("--user", help="owner/contributor ID, exact name, or email")
    list_projects.add_argument("--query", help="filter title and description")
    search_projects = commands.add_parser("search-projects", help="search projects by text")
    search_projects.add_argument("--query", required=True, help="text to find in title/description")
    search_projects.add_argument("--user", help="limit results to a user")

    edit_project = commands.add_parser("edit-project", help="edit project fields or contributors")
    edit_project.add_argument("--project", required=True, help="project ID or exact title")
    edit_project.add_argument("--title", help="new project title")
    edit_project.add_argument("--description", help="new project description")
    edit_project.add_argument("--due-date", help="new due date in YYYY-MM-DD format")
    edit_project.add_argument("--clear-due-date", action="store_true", help="remove the due date")
    edit_project.add_argument("--add-contributor", action="append", default=[], help="add a user")
    edit_project.add_argument("--remove-contributor", action="append", default=[], help="remove a user")

    add_task = commands.add_parser("add-task", help="add a task to a project")
    add_task.add_argument("--project", required=True, help="project ID or exact title")
    add_task.add_argument("--title", required=True, help="task title")
    add_task.add_argument("--assigned-to", help="assignee ID, exact name, or email")
    list_tasks = commands.add_parser("list-tasks", help="list tasks, optionally by project")
    list_tasks.add_argument("--project", help="project ID or exact title")
    edit_task = commands.add_parser("edit-task", help="edit a task title or assignee")
    edit_task.add_argument("--task", required=True, help="task ID or exact title")
    edit_task.add_argument("--title", help="new task title")
    edit_task.add_argument("--assigned-to", help="new assignee ID, name, or email")
    edit_task.add_argument("--unassign", action="store_true", help="clear the current assignee")
    complete_task = commands.add_parser("complete-task", help="mark a task as done")
    complete_task.add_argument("--task", required=True, help="task ID or exact title")
    complete_task.add_argument("--project", help="scope a repeated task title to a project")

    return parser


def _print_users(users: list[User]) -> None:
    """Render users as a readable table."""
    rows = [[user.id, user.name, user.email] for user in users]
    print_table("Users", ["ID", "Name", "Email"], rows)
    if not users:
        print("No users found.")


def _print_projects(projects: list[Project], manager: ProjectManager) -> None:
    """Render projects with owner and contributor names."""
    rows = []
    for project in projects:
        owner = manager.get_user(project.owner_id).name
        contributors = ", ".join(manager.get_user(item).name for item in project.contributor_ids) or "—"
        rows.append([project.id, project.title, owner, project.due_date or "—", contributors])
    print_table("Projects", ["ID", "Title", "Owner", "Due", "Contributors"], rows)
    if not projects:
        print("No projects found.")


def _print_tasks(tasks: list[Task], manager: ProjectManager) -> None:
    """Render tasks with project and assignee names."""
    rows = []
    for task in tasks:
        project = manager.get_project(task.project_id).title
        assignee = manager.get_user(task.assigned_to).name if task.assigned_to else "—"
        rows.append([task.id, task.title, project, task.status, assignee])
    print_table("Tasks", ["ID", "Title", "Project", "Status", "Assigned to"], rows)
    if not tasks:
        print("No tasks found.")


def dispatch(args: argparse.Namespace, manager: ProjectManager) -> None:
    """Execute a parsed command using the project manager and print its result."""
    if args.command == "add-user":
        print(f"Created user: {manager.add_user(args.name, args.email)}")
    elif args.command == "list-users":
        _print_users(manager.list_users())
    elif args.command == "edit-user":
        print(f"Updated user: {manager.edit_user(args.user, args.name, args.email)}")
    elif args.command == "add-project":
        project = manager.add_project(
            args.user, args.title, args.description, args.due_date, args.contributor
        )
        print(f"Created project: {project}")
    elif args.command in ("list-projects", "search-projects"):
        _print_projects(manager.list_projects(args.user, args.query), manager)
    elif args.command == "edit-project":
        project = manager.edit_project(
            args.project,
            title=args.title,
            description=args.description,
            due_date=args.due_date,
            clear_due_date=args.clear_due_date,
            add_contributors=args.add_contributor,
            remove_contributors=args.remove_contributor,
        )
        print(f"Updated project: {project}")
    elif args.command == "add-task":
        print(f"Created task: {manager.add_task(args.project, args.title, args.assigned_to)}")
    elif args.command == "list-tasks":
        _print_tasks(manager.list_tasks(args.project), manager)
    elif args.command == "edit-task":
        task = manager.edit_task(
            args.task, title=args.title, assigned_to=args.assigned_to, unassign=args.unassign
        )
        print(f"Updated task: {task}")
    elif args.command == "complete-task":
        print(f"Completed task: {manager.complete_task(args.task, args.project)}")
    else:
        raise TrackerError(f"Unsupported command: {args.command}")


def main(argv: list[str] | None = None) -> int:
    """Run the CLI and return a process-style exit status."""
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s: %(message)s",
    )
    try:
        manager = ProjectManager(args.data_dir)
        dispatch(args, manager)
    except (TrackerError, DataStoreError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        LOGGER.debug("Command failed", exc_info=True)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
