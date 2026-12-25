# PatchLab — Technical Requirements Document (TRD)

**Version:** 0.1  
**Status:** Implementation baseline  
**Companion documents:** `MVP.md`, `PRD.md`, `SECURITY_GUIDELINES.md`

## 1. Technical summary

PatchLab is a Python package with a Typer-based CLI. It reads bundled challenge manifests, creates learner workspaces, starts a fixed Docker runner for evaluation, and stores local progress in SQLite. Challenge content is packaged as data and is separated from the engine.

## 2. Technology decisions

| Concern | Selected technology | Implementation note |
|---|---|---|
| Runtime | Python 3.11+ | `tomllib` is available in the standard library |
| CLI framework | Typer | Command and argument parsing |
| Terminal output | Rich | Tables, status and bounded output presentation |
| Metadata | TOML | Versioned `challenge.toml` manifests |
| Progress | SQLite | Standard-library `sqlite3` |
| App data paths | platformdirs | Cross-platform user data locations |
| Runner | Docker CLI | Invoked with argument arrays, never through a shell |
| Challenge test runner | Pytest | Installed only in the approved runner image |
| Project tests | Pytest | Unit, CLI, integration and security tests |
| Lint/format | Ruff | CI quality gate |
| Packaging | `pyproject.toml` | `patchlab` console-script entry point |
| CI | GitHub Actions | Lint and test pull requests without secrets |

Dependency versions must be reviewed and pinned/locked for release. Do not use floating `latest` image tags.

## 3. Architecture and module boundaries

```text
CLI (Typer)
  └── Application services / command handlers
        ├── Catalog + manifest validator
        ├── Workspace manager
        ├── Hint reader
        ├── Evaluation service
        │     └── Docker runner adapter
        └── Progress repository (SQLite)

Packaged challenge data
  ├── manifests and learner README
  ├── starter files
  ├── trusted tests
  ├── hints
  └── reference solutions
```

### Module responsibilities

- `cli.py`: creates the Typer application and registers command groups. It should not contain business logic.
- `commands/`: thin command handlers; parse arguments, call services and render results.
- `core/catalog.py`: discovers bundled manifests and returns validated challenge records.
- `core/manifest.py`: validates manifest types, required keys, bounds, IDs and schema version.
- `core/workspace.py`: creates, locates and safely resets workspaces.
- `core/evaluator.py`: coordinates check execution and translates runner results into domain results.
- `runners/base.py`: defines a small runner interface and typed result object.
- `runners/docker.py`: constructs and runs the fixed Docker invocation.
- `storage/progress.py`: owns SQLite schema and transactional reads/writes.
- `display/terminal.py`: Rich rendering helpers; presentation only.

Dependencies flow inward: CLI/commands call core services. Core services must not import Typer or Rich. Runner and storage interfaces should be injectable so unit tests can use fakes.

## 4. Proposed repository structure

```text
PatchLab/
├── src/
│   └── patchlab/
│       ├── __init__.py
│       ├── cli.py
│       ├── commands/
│       ├── core/
│       ├── runners/
│       ├── storage/
│       ├── display/
│       └── data/
│           ├── challenges/python/
│           │   ├── py-001/
│           │   ├── py-002/
│           │   ├── py-003/
│           │   ├── py-004/
│           │   └── py-005/
│           └── runner/python/
│               ├── Dockerfile
│               ├── requirements.txt
│               └── runner_entry.py
├── tests/
│   ├── unit/
│   ├── cli/
│   ├── integration/
│   └── security/
├── docs/
│   ├── architecture.md
│   └── challenge-authoring.md
├── .github/
│   ├── CODEOWNERS
│   ├── ISSUE_TEMPLATE/
│   └── workflows/ci.yml
├── README.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── LICENSE
├── pyproject.toml
└── .gitignore
```

The five planning documents may be stored in `docs/specs/`. Keep these specification files separate from user-facing project docs if the repository layout needs to distinguish product planning from shipped documentation. The runner build context must be included in the Python wheel as package data so `patchlab setup` works after installation, not only from a source checkout.

## 5. Challenge package format

Each challenge is a directory with this structure:

```text
py-001/
├── challenge.toml
├── README.md
├── starter/       # copied to learner workspace
├── tests/         # trusted; never copied to learner workspace
├── hints/         # displayed by PatchLab
└── reference/     # trusted; never copied to learner workspace
```

### 5.1 Manifest schema

Example:

```toml
schema_version = 1
id = "PY-001"
title = "Fix the calculator"
language = "python"
difficulty = "beginner"
description = "Fix incorrect calculator behaviour."
estimated_minutes = 20
tags = ["debugging", "functions", "testing"]
runner = "python-pytest"
timeout_seconds = 10
```

### 5.2 Validation rules

- `schema_version`: integer; only supported versions accepted.
- `id`: required, unique, uppercase pattern such as `PY-001`; reject path separators and traversal strings.
- `title`: non-empty string with a reasonable maximum length.
- `language`: exactly `python` in v0.1.
- `difficulty`: one of `beginner`, `intermediate`, `advanced`.
- `description`: non-empty string.
- `estimated_minutes`: positive integer with an implementation-defined upper bound.
- `tags`: list of bounded strings.
- `runner`: exactly the allow-listed value `python-pytest`.
- `timeout_seconds`: integer within a fixed safe range; default maximum 30 seconds.
- Reject unknown or missing required fields according to the schema policy. A future schema version requires an explicit migration or compatibility decision.
- Limit manifest file size before parsing; do not assume arbitrary TOML input is cheap to parse.

The manifest must not contain shell commands, arbitrary Docker options, image names, mount paths, environment variables or executable hooks.

### 5.3 Challenge content rules

- `README.md` explains the problem, expected behaviour and learner task.
- `starter/` contains only files the learner is expected to change.
- `tests/` contains reviewed, trusted evaluation tests.
- `hints/01.md` through `hints/03.md` reveal progressively more guidance, not the full reference solution.
- `reference/` is for maintainer review and documentation; it is never copied into the learner workspace or mounted into the runner.

## 6. CLI contract

| Command | Required arguments/options | Behaviour |
|---|---|---|
| `patchlab doctor` | none | Check Python, Docker CLI/daemon, runner image and paths |
| `patchlab setup` | no required arguments | Build the local runner image from the packaged, pinned runner context |
| `patchlab list` | optional `--difficulty`, `--tag` | List valid bundled challenges deterministically |
| `patchlab show <ID>` | challenge ID | Show learner-facing metadata and description |
| `patchlab start <ID>` | challenge ID | Create workspace; never overwrite existing work silently |
| `patchlab hint <ID> --level N` | ID, level 1–3 | Display one hint |
| `patchlab check <ID>` | challenge ID | Execute approved tests in sandbox and save result |
| `patchlab reset <ID>` | ID; optional `--yes` | Confirm and reset only that challenge workspace |
| `patchlab progress` | optional `--all` if useful | Display attempts and current status |

### Exit codes

| Code | Meaning |
|---:|---|
| 0 | Command succeeded; for `check`, all tests passed |
| 1 | Evaluation completed but one or more tests failed |
| 2 | Invalid command, challenge ID or manifest |
| 3 | Docker/runner unavailable or setup failure |
| 4 | Evaluation timed out or exceeded a resource limit |
| 5 | Security, path validation or workspace safety failure |
| 6 | Unexpected internal error; show a concise error ID/message |

Use stable exit codes and document them. Do not encode the test count into the exit code.

## 7. Workspace and application data

Use `platformdirs` to resolve application-owned directories. Suggested layout:

```text
<user-data-dir>/PatchLab/
├── workspaces/
│   ├── PY-001/
│   └── ...
└── progress.sqlite3

<user-cache-dir>/PatchLab/
└── runner metadata / temporary cache
```

Use `importlib.resources` to read bundled challenge and runner assets so they work after installation from a wheel. Copy only `starter/` plus learner-facing instructions into a workspace. The trusted tests and reference solutions stay in the installed challenge data.

Workspace requirements:

- Resolve and validate the target path under the workspace root before any copy or delete operation.
- Reject path traversal and symlink escape attempts.
- Do not overwrite an existing workspace without explicit user action.
- Reset only the selected, validated PatchLab workspace.
- Avoid following symlinks while recursively deleting user-controlled workspace content.
- Use an atomic temporary directory plus rename where practical for initial creation.

## 8. SQLite progress model

Minimum table:

```sql
CREATE TABLE IF NOT EXISTS challenge_progress (
    challenge_id TEXT PRIMARY KEY,
    status TEXT NOT NULL CHECK (status IN ('not_started', 'in_progress', 'completed')),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    last_attempt_at TEXT,
    completed_at TEXT
);
```

Store UTC ISO-8601 timestamps. Use parameterised SQL queries and transactions. Progress is local user data, not an authoritative grading record. Resetting a workspace should not silently delete progress; define and document whether a reset preserves attempts (v0.1: preserve attempts and completion history unless a separate future command is added).

## 9. Execution design

### 9.1 Host-to-container flow

1. Resolve challenge ID from the validated bundled catalog.
2. Resolve its learner workspace and confirm it is inside the PatchLab workspace root.
3. Resolve the trusted test directory from packaged challenge data, not from the learner workspace.
4. Construct a fixed Docker argument array using the known runner image and known command.
5. Mount learner workspace read-only at `/workspace`.
6. Mount trusted tests read-only at `/opt/patchlab/tests`.
7. Mount only bounded temporary storage (for example `/tmp`) as writable tmpfs.
8. Run as an unprivileged container user with no network and resource/time limits.
9. Capture bounded stdout/stderr, classify the outcome, and remove the container.
10. Save the result in SQLite.

Tests must remain outside the learner's writable workspace. The learner's code and trusted tests run in the same container, so local evaluation is not anti-cheat or tamper-proof; it is feedback for practice, not an online certification result.

### 9.2 Required container controls

- `--network=none`.
- `--read-only` container root filesystem.
- `--cap-drop=ALL`.
- `--security-opt=no-new-privileges:true`.
- Keep Docker's default seccomp profile and host AppArmor/SELinux confinement enabled where available.
- Run as a non-root UID/GID.
- Set memory, CPU, PID and execution-time limits.
- Use a bounded tmpfs for temporary writes.
- Mount workspace read-only and trusted tests read-only.
- Do not mount the PatchLab source directory, home directory, arbitrary host paths, Docker socket, devices or credentials.
- Do not use `--privileged`, host networking, host PID namespace or disabled security profiles.
- Use a verified image digest; never use `latest`.

### 9.3 Docker invocation

Use `subprocess.Popen()` with an argument list and `shell=False`. Stream stdout/stderr through bounded collectors; stop the run if an output cap is exceeded. Apply a host-side timeout as a second control. On timeout, terminate the Docker client, stop/remove any created container and return exit code 4. Do not use unbounded `capture_output=True` for untrusted program output. Never interpolate user-supplied strings into shell commands.

The runner Dockerfile, pinned requirements and fixed runner entrypoint live in `src/patchlab/data/runner/python/` and must be included in the built wheel. `patchlab setup` materialises this trusted build context into an application cache/build directory and calls `docker build` with a fixed image tag. Pin the base image by a verified digest in the Dockerfile and pin runner dependencies to exact reviewed versions. Do not invent or guess a digest. The initial build may need internet access to obtain the base image; subsequent challenge checks use the local image.

### 9.4 Cross-platform handling

The Docker adapter must handle Windows, macOS and Linux path syntax. Use Docker's `--mount` syntax and a tested path-normalisation helper. Before running learner code, reject symlinks in the challenge workspace or stage a safe, symlink-free snapshot; do not let a workspace symlink expose an unrelated host path. Add integration tests on each supported OS in CI where feasible. If a host cannot satisfy the sandbox requirements, fail closed and explain the prerequisite rather than silently executing code on the host.

## 10. Error model

Use typed domain errors, for example:

- `ChallengeNotFoundError`
- `ManifestValidationError`
- `WorkspaceExistsError`
- `UnsafeWorkspacePathError`
- `DockerUnavailableError`
- `RunnerSetupError`
- `RunnerTimeoutError`
- `EvaluationError`

Command handlers convert these into concise user-facing messages and stable exit codes. Do not print secrets or full host environment variables.

## 11. Testing requirements

### Unit tests

- Manifest parsing and validation, including malformed TOML and oversized manifest rejection.
- Catalog ordering and duplicate ID detection.
- Workspace path validation and safe copy/reset.
- Progress repository CRUD and transactions.
- Docker argument construction using a fake process runner.
- Result classification and output truncation.

### CLI tests

- Help output and each command's success/error behaviour.
- Invalid challenge IDs and hint levels.
- Existing workspace is not overwritten.
- Progress output after successful/failed evaluation.

### Integration tests

- Full local workflow using a temporary application-data directory.
- Docker image setup and a known passing/failing challenge, when Docker is available.
- Cleanup after normal completion and timeout.

### Security tests

- `../` traversal and absolute path rejection.
- Symlink escape attempts.
- Manifest command injection strings are rejected/ignored as invalid fields.
- Learner workspace cannot write to trusted tests or host source directories.
- No host path or Docker socket appears in mounts.
- Network is disabled and limits are present in the generated Docker invocation.
- Container failure does not leave a long-running container behind.

Docker-dependent tests may be marked and skipped when Docker is unavailable, but CI must run them on at least one supported runner before release.

## 12. Packaging and CI

- Use a `src/` package layout.
- Expose `patchlab` through a `console_scripts`/project script entry point.
- Include challenge assets in the built wheel and test the wheel installation, not only editable installation.
- CI should run Ruff and Pytest on pull requests.
- CI for contributions from forks must not expose repository secrets to untrusted code.
- Keep workflow permissions minimal and pin third-party GitHub Actions to reviewed versions/SHAs in release-hardening work.

## 13. Architecture decisions to preserve

1. CLI handlers contain little or no business logic.
2. Challenge data is separate from engine code.
3. Manifest data cannot choose arbitrary execution behaviour.
4. Learner workspaces are copies, not edits to bundled source.
5. Trusted test data is outside the learner workspace.
6. Docker is the only v0.1 execution backend; no host fallback.
7. All local evaluation is explicitly non-authoritative.
8. New languages and external challenge packs require separate compatibility and security design.

## 14. Reference documentation

- [Python `tomllib`](https://docs.python.org/3.11/library/tomllib.html)
- [Python `subprocess`](https://docs.python.org/3/library/subprocess.html)
- [Python packaging entry points](https://packaging.python.org/en/latest/specifications/entry-points/)
- [Typer](https://typer.tiangolo.com/)
- [Rich](https://rich.readthedocs.io/)
- [Pytest](https://docs.pytest.org/en/stable/)
- [Docker run reference](https://docs.docker.com/reference/cli/docker/container/run/)
- [Docker security](https://docs.docker.com/engine/security/)
- [Docker rootless mode](https://docs.docker.com/engine/security/rootless/)
- [GitHub protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
