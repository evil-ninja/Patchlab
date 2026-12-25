# Architecture

PatchLab is a local Python CLI. Typer parses commands, command handlers call
services, and Rich renders results. The services do not depend on terminal
presentation.

## Components

- `core/catalog.py` and `core/manifest.py` discover and validate bundled
  challenge metadata.
- `core/workspace.py` creates independent workspace copies and validates
  paths before execution or reset.
- `core/hints.py` reads the requested bundled hint.
- `core/evaluator.py` coordinates the runner and progress storage.
- `core/environment.py` reports prerequisites for the doctor command.
- `runners/docker.py` builds and verifies the approved image and constructs
  the fixed, restricted Docker invocation.
- `storage/progress.py` owns the versioned SQLite schema and transactions.
- `display/terminal.py` renders human-readable output.

## Data flow

Starting a challenge copies its starter files and instructions into the
application data directory. Checking validates the workspace, stages only the
bundled trusted tests, and runs them alongside the read-only workspace in
Docker. The runner returns bounded output and a status. The evaluator records
executed attempts in SQLite.

The installed package contains manifests, starters, hints, tests, references
and the pinned runner build context. Reference solutions and trusted tests are
never copied into a learner workspace. Runner metadata lives in the application
cache. Paths are selected with platformdirs.

## Boundaries

Only bundled Python challenges can run. The manifest cannot choose a command,
image or host mount. Browsing and hints do not require Docker. Progress is
local learning feedback and survives workspace resets.
