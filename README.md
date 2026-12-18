# Project Tracker CLI

A Python 3.10+ command-line application for managing users, projects, and tasks. It uses object-oriented domain models, local JSON persistence, explicit relationship validation, and Rich tables for readable terminal output.

## Features

- Create, list, and edit users; email addresses are unique and normalized.
- Create, edit, list, and search projects; projects have one owner and may have multiple contributors.
- Create, edit, list, and complete tasks; each task belongs to one project and may be assigned to one user.
- Task assignees are automatically made project contributors (unless they are already the owner), so a user's project listing includes projects they contribute to.
- Resolve references by ID or exact name/title/email. Ambiguous names or titles are rejected with a prompt to use the stable ID.
- Persist data as JSON using atomic file replacement. Missing files begin as empty collections; malformed JSON and broken relationships produce actionable errors rather than silently destroying data.
- Rich-formatted tables, standard-library `argparse`, `logging`, and `unittest`.

## Requirements and installation

Python 3.10 or later is required. From the repository root, create an isolated environment and install dependencies:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate with `.venv\\Scripts\\Activate.ps1` instead of the `source` command. The only runtime third-party dependency is [Rich](https://pypi.org/project/rich/). If Rich is unavailable, the application still prints plain-text tables.

## Quick start

Commands below run from the repository root. `--data-dir` is optional and defaults to `data/`; it must appear before the subcommand when supplied.

```sh
python main.py add-user --name "Alex" --email "alex@example.com"
python main.py add-user --name "Sam" --email "sam@example.com"
python main.py add-project --user "Alex" --title "CLI Tool" --description "A developer utility" --due-date 2027-01-30 --contributor "Sam"
python main.py add-task --project "CLI Tool" --title "implement add-task" --assigned-to "Sam"
python main.py list-users
python main.py list-projects --user "Sam"
python main.py search-projects --query "developer"
python main.py list-tasks --project "CLI Tool"
python main.py complete-task --task "implement add-task" --project "CLI Tool"
```

The initial `data/*.json` files are empty arrays. The commands above populate them locally. To keep test or development data separate, pass a different directory:

```sh
python main.py --data-dir .local-data add-user --name "Alex" --email "alex@example.com"
```

## Command reference

| Command | Important options | Purpose |
| --- | --- | --- |
| `add-user` | `--name`, `--email` | Create a user |
| `list-users` | — | List users |
| `edit-user` | `--user`, `--name`, `--email` | Update a user |
| `add-project` | `--user`, `--title`, optional `--description`, `--due-date`, repeatable `--contributor` | Create a project |
| `list-projects` | optional `--user`, `--query` | List projects, optionally scoped to a user or text |
| `search-projects` | `--query`, optional `--user` | Search project title and description |
| `edit-project` | `--project`, optional `--title`, `--description`, `--due-date`, `--clear-due-date`, repeatable `--add-contributor` / `--remove-contributor` | Update project data and membership |
| `add-task` | `--project`, `--title`, optional `--assigned-to` | Create a task |
| `list-tasks` | optional `--project` | List tasks |
| `edit-task` | `--task`, optional `--title`, `--assigned-to`, `--unassign` | Update task data |
| `complete-task` | `--task`, optional `--project` | Mark a task `done` |

Use `python main.py --help` or `python main.py add-project --help` for complete option help. User references can be IDs, exact display names, or email addresses. Project and task references can be IDs or exact titles. Use IDs whenever duplicate names/titles exist.

## Data model and storage

- `User` owns projects and may contribute to many projects.
- `Project` has one owner, zero or more contributors, and zero or more tasks.
- `Task` belongs to exactly one project and can have one assignee.
- IDs are generated as short UUID-based identifiers (`usr_…`, `prj_…`, `tsk_…`).
- `data/users.json`, `data/projects.json`, and `data/tasks.json` are version-control-friendly JSON arrays. Writes use a temporary file followed by an atomic replace. Back up these files before manual edits.

## Tests

Run the standard-library unit and CLI tests:

```sh
python -m unittest discover -v
```

The suite covers model validation, serialization, relationship visibility, persistence reloads, malformed-file handling, ambiguous references, command output, and nonzero error exits. Tests use temporary directories and do not modify the checked-in sample JSON.

## Repository layout

```text
.
├── data/                 # Empty JSON collection files used by default
├── models/               # User, Project, and Task domain models
├── tests/                # unittest model, manager, and CLI coverage
├── utils/                # JSON persistence, manager, and Rich/plain formatting
├── main.py               # argparse entry point
├── pyproject.toml        # Project metadata and pytest discovery settings
├── requirements.txt      # Runtime dependency
└── README.md
```

## Known limitations

- This is a local, single-process tool; concurrent writers are not coordinated or locked.
- JSON files are suitable for coursework and small personal trackers, not high-volume or multi-host use.
- There is no authentication/authorization layer, GUI, deletion workflow, or automatic migration framework.
- Due dates are validated as calendar dates but are not checked against the current date.
- Task membership is represented by one assignee; multiple contributors are modeled at the project level.
# Python-Project-Management-CLI-Tool
# Python-Project-Management-CLI-Tool
