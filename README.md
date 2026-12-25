# PatchLab

Learn. Debug. Test. Build. Contribute.

PatchLab is a local-first CLI for practising software maintenance through five
Python challenges. Edit a workspace in your own editor and check it using a
restricted Docker container. Progress stays on your machine.

## Install

You need Python 3.11 or later and a local Docker Linux daemon. On Windows,
use Docker Desktop with the WSL 2 backend and Linux containers. Docker is
optional for browsing challenges and reading hints.

From a checkout, create a virtual environment on Windows PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -c constraints.txt .
patchlab doctor
patchlab setup
```

On macOS or Linux, activate the environment with
`source .venv/bin/activate`. The remaining commands are the same. The runner
requires a local Docker endpoint with the security and resource controls
described in [the runner guide](docs/runner-security.md). Platform verification
is tracked in the [release checklist](docs/release-checklist.md).

`doctor` reports missing prerequisites. On a fresh install it returns 3 until
the runner image is prepared. Start Docker, run `setup`, then run `doctor`
again. The first build may need internet access. Repeating `setup` reuses the
verified local image. Checks run without network access in the container.

## Complete a challenge

```text
patchlab list
patchlab list --difficulty beginner
patchlab list --tag debugging
patchlab show PY-001
patchlab start PY-001
patchlab hint PY-001 --level 1
```

Open the workspace path printed by `start` in your editor. Read its
`README.md` and edit `calculator.py` so division by zero raises
`ValueError`. Save the file, then run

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

## Development

```text
python -m pip install -c constraints.txt -e ".[dev]"
python -m ruff check .
python -m ruff format --check .
python -m pytest -m "not docker" -q
python -m pytest -m docker -q
```

Docker tests skip when the CLI or daemon is unavailable locally. Set
`PATCHLAB_REQUIRE_DOCKER=1` to make that a failure. See
[CONTRIBUTING.md](CONTRIBUTING.md), [architecture](docs/architecture.md),
[challenge authoring](docs/challenge-authoring.md), and
[SECURITY.md](SECURITY.md). PatchLab is licensed under [Apache-2.0](LICENSE).
