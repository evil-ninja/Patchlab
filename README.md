# PatchLab

Learn. Debug. Test. Build. Contribute.

PatchLab is a local-first CLI for practising software maintenance through five
Python challenges. Edit a workspace in your own editor and check it using a
restricted Docker container. Progress stays on your machine.

[Explore the PatchLab walkthrough and V2 update](https://www.portfolio-garvit-hada.in/patchlab/)

## 1. Get the project

You need Python 3.11 or later and a local Docker Linux daemon. On Windows,
use Docker Desktop with the WSL 2 backend and Linux containers. Docker is
optional for browsing challenges and reading hints.

Install Git and Python first. If you already have a checkout, open a terminal
in the folder containing `pyproject.toml` and skip the clone.

```sh
git clone https://github.com/evil-ninja/Patchlab.git
cd Patchlab
```

## 2. Install the CLI

Choose one set of commands. Keep the terminal open for the next steps.
If you return later, run the activation command again from the project root.

### Windows PowerShell

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -c constraints.txt .
patchlab --help
```

If PowerShell blocks activation, use `.\.venv\Scripts\python.exe` in place
of `python` for the install command and `.\.venv\Scripts\patchlab.exe`
in place of `patchlab` below.

### Linux or macOS

```sh
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -c constraints.txt .
patchlab --help
```

## 3. Prepare the runner

You can skip this step to explore the catalog. Before checking a solution,
start Docker. On Windows, open Docker Desktop and wait for its Linux engine
to start. Run these commands one at a time.

```text
docker version
patchlab doctor
patchlab setup
patchlab doctor
```

1. Confirm that `docker version` shows both a client and a server.
2. On a fresh install, the first `doctor` can report a missing runner image
   and exit with code 3. Resolve any other failed checks before continuing.
3. Run `setup` to build the runner. The first build may need internet access.
   Repeating the command reuses the verified image.
4. Confirm that every line of the second `doctor` reports `OK`. If a check
   fails, follow its message and see the [runner guide](docs/runner-security.md).

Checks run without container networking. See the [release checklist](docs/release-checklist.md)
for platform coverage. Docker execution on macOS still needs verification.

### If the runner is unavailable

- **Docker daemon failed.** Start Docker and wait for `docker version` to
  show a server. On Windows, confirm Docker Desktop is using WSL 2 and
  Linux containers. Run `patchlab doctor` again before preparing the image.
- **Outdated metadata.** Check which installation you are using with
  `Get-Command patchlab` in PowerShell or `command -v patchlab` in Bash.
  Activate the intended environment. If you installed an older checkout,
  run `python -m pip install -c constraints.txt .` from the updated checkout.
  Run `patchlab setup` and then `patchlab doctor` in that same environment.
- **Runner tag belongs to a different build.** Setup stops to preserve
  the existing image. Follow the [image checks](docs/runner-security.md#image-conflicts)
  before trying again.

## 4. Complete your first challenge

```text
patchlab list
patchlab show PY-001
patchlab start PY-001
```

The list should contain five challenges. Use `patchlab list --difficulty beginner`
or `patchlab list --tag debugging` to narrow it down.

Open the workspace path printed by `start` in your editor. Read its
`README.md`. Run `patchlab check PY-001` once to see the starter fail.
Use `patchlab hint PY-001 --level 1` if you need a clue.

In the workspace copy of `calculator.py`, edit `divide` so a zero divisor
raises `ValueError` and valid division still works. Save your edit, then run

```text
patchlab check PY-001
patchlab progress
```

If the check fails, read the feedback, edit the file and check again. Hints
are available at levels 1, 2 and 3. A passing check marks the challenge
completed. Progress and attempts are stored in local SQLite. Completion
history survives later checks and resets.

To remove a workspace and its edits, run `patchlab reset PY-001` and confirm
the displayed path. Use `--yes` only when you intend to remove it. Starting
an existing workspace preserves your edits. Keep the `.patchlab-workspace`
marker in place so PatchLab can verify ownership.

## Commands and exit codes

Use `patchlab --help` or `patchlab COMMAND --help` for options. Check returns
0 for a pass, 1 for failed tests, 2 for an invalid ID or manifest, 3 for
runner or setup failure, 4 for a resource limit, 5 for a workspace safety
failure, and 6 for an internal or progress storage error.

## Repository layout and development

| Path | Purpose |
| --- | --- |
| `src/patchlab/commands/`, `display/` | CLI commands and terminal output |
| `src/patchlab/core/`, `storage/` | Challenge logic, workspaces and local progress |
| `src/patchlab/runners/`, `data/` | Docker adapter, runner resources and bundled challenges |
| `tests/` | Unit, CLI, security and Docker integration tests |
| `docs/` | Architecture, challenge authoring, runner controls and release checks |
| `scripts/verify_packaging.py` | Build and inspect a wheel, then exercise a fresh install outside the checkout |
| `.github/` | CI workflow and code ownership |

From the repository root with the virtual environment active, run

```text
python -m pip install -c constraints.txt -e ".[dev]"
python -m ruff check .
python -m ruff format --check .
python -m pytest -m "not docker" -q
python -m pytest -m docker -q
python scripts/verify_packaging.py
```

The packaging check downloads dependencies and creates a temporary environment.
Its `doctor` can exit with 3 before setup. Check the script's own exit code
with `$LASTEXITCODE` in PowerShell or `echo $?` in Bash. Zero means it passed.

Docker tests skip when the CLI or daemon is unavailable locally. Set
`PATCHLAB_REQUIRE_DOCKER=1` to make that a failure. See
[CONTRIBUTING.md](CONTRIBUTING.md), [architecture](docs/architecture.md),
[challenge authoring](docs/challenge-authoring.md), and
[SECURITY.md](SECURITY.md). PatchLab is licensed under [Apache-2.0](LICENSE).
