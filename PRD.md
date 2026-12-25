# PatchLab — Product Requirements Document (PRD)

**Version:** 0.1  
**Status:** Baseline for implementation  
**Product type:** Open-source, local-first CLI learning utility

## 1. Product overview

PatchLab helps people practise software engineering through realistic maintenance tasks rather than isolated syntax exercises. It provides a local collection of small codebases containing deliberate defects or incomplete behaviour. A learner inspects and edits a workspace, then runs a trusted evaluation suite in a restricted container.

PatchLab is also designed as a community project. In the first release, community contributions enter through reviewed pull requests to the main repository; a self-service third-party challenge marketplace is not part of v0.1.

## 2. Problem statement

Many learners can write small programs but have limited experience with common engineering work: reading unfamiliar code, reproducing a defect, tracing behaviour, handling edge cases, writing regression tests and changing existing code without breaking it. PatchLab provides a consistent, reproducible place to practise these workflows.

## 3. Product goals

1. Make practical software-engineering exercises available from the terminal.
2. Let a learner work in their own editor with a normal local file system.
3. Provide deterministic, understandable feedback through tests.
4. Keep learning progress locally without requiring an account.
5. Make challenge authoring straightforward for community contributors.
6. Separate the PatchLab engine from challenge content so future challenge packs and language runners can be added without redesigning the CLI.

## 4. Non-goals

PatchLab v0.1 is not an online judge, coding interview platform, IDE, course marketplace, AI tutor, remote execution service or anti-cheat assessment system. It will not execute arbitrary downloaded challenge packs. It will not guarantee that a learner cannot modify local code or locally stored progress.

## 5. Target users and needs

| Persona | Need | v0.1 value |
|---|---|---|
| Beginner learner | Understand a small codebase and fix one clear problem | Beginner challenges and progressive hints |
| College student | Practise work beyond textbook exercises | Realistic code, tests and repeatable workflows |
| Junior developer | Build confidence reading and maintaining existing code | Intermediate tasks and test feedback |
| Experienced developer | Share knowledge and contribute meaningful engineering work | Challenge authoring, tests, documentation and core-engine issues |
| Educator / mentor | Reuse practical exercises | Bundled challenge format and reproducible local execution |

## 6. Primary user journey

1. The user installs the Python package.
2. The user runs `patchlab doctor` to check Python, Docker and runner readiness.
3. The user runs `patchlab setup` to build or acquire the approved runner image once.
4. The user runs `patchlab list` and `patchlab show PY-001`.
5. The user runs `patchlab start PY-001`.
6. PatchLab copies only learner-editable starter files into an application-owned workspace.
7. The user edits the workspace using any editor.
8. The user optionally runs `patchlab hint PY-001 --level 1`.
9. The user runs `patchlab check PY-001`.
10. PatchLab executes the trusted tests and learner code in a restricted container, shows bounded output, and records the result locally.
11. The user runs `patchlab progress` to see attempts and completion state.

## 7. Functional requirements

### FR-01 — Environment diagnosis

`patchlab doctor` must report the PatchLab version, Python compatibility, Docker CLI availability, Docker daemon availability, runner-image readiness and writable application-data location. It must offer actionable remediation without attempting privileged repairs.

### FR-02 — Runner setup

`patchlab setup` must prepare the single approved Python runner image. The image must be built locally from the runner build context shipped inside the installed PatchLab package. Its base image and runner dependencies must be pinned to verified versions/digests. The initial build may require internet access; after a successful build, challenge checks must work without network access. Setup must fail clearly if Docker is unavailable.

### FR-03 — Challenge discovery

`patchlab list` must display challenge ID, title, difficulty, language and tags. It must support deterministic ordering. Invalid manifests must be reported as catalog errors and must not be executed.

### FR-04 — Challenge details

`patchlab show <ID>` must show the challenge description, learning objectives, expected behaviour, difficulty, estimated duration and available hint levels. It must not expose reference solutions.

### FR-05 — Workspace creation

`patchlab start <ID>` must create an independent workspace under PatchLab's application-data directory. Only the `starter/` content and learner-facing instructions are copied. Trusted tests, runner scripts and reference solutions remain outside the writable workspace. Starting an existing workspace must not overwrite user changes; the command should explain how to continue or reset.

### FR-06 — Progressive hints

`patchlab hint <ID> --level N` must display one of the challenge's approved hints. It must validate the challenge ID and level. It must not print or copy the reference solution.

### FR-07 — Evaluation

`patchlab check <ID>` must confirm that the workspace exists, validate its location, run the approved test command through the Docker runner, enforce time and resource limits, show a concise result and record the attempt. The user must not be able to supply arbitrary commands, Docker flags, image names, mount points or test paths.

### FR-08 — Progress

`patchlab progress` must show attempts, status and last check for bundled challenges. A challenge is marked complete only when the approved evaluation returns success. Progress is local and is not represented as secure certification.

### FR-09 — Reset

`patchlab reset <ID>` must display the exact workspace it intends to remove and require confirmation unless `--yes` is supplied. It must only delete a path that is proven to be inside PatchLab's workspace root. It must reject symlink or traversal attempts and never accept an arbitrary filesystem path from the user.

### FR-10 — CLI help and errors

The CLI must provide top-level and command help. Errors must be understandable and must not expose secrets, full environment variables or unnecessary internal tracebacks. A debug mode may be added later; it is not required in v0.1.

## 8. Initial content requirements

The release contains five Python challenges:

- `PY-001`: Fix a calculator with incorrect edge-case behaviour.
- `PY-002`: Reject invalid order quantities and preserve valid behaviour.
- `PY-003`: Repair a CSV reader for malformed and edge-case records.
- `PY-004`: Add a regression test that captures an existing defect.
- `PY-005`: Fix stale cache behaviour and prove the fix with tests.

Every challenge must have a valid versioned manifest, learner-facing README, starter files, trusted tests, three hints and a reference solution. The challenge authoring guide defines the exact format.

## 9. Non-functional requirements

### Usability

- All primary tasks must be achievable from the terminal.
- Output must identify the challenge, action and next useful step.
- The user must be able to edit files with any text editor.

### Portability

- Support Python 3.11 or later.
- Target Windows, macOS and Linux where a supported Docker Engine or Docker Desktop installation is available.
- Use platform-aware application directories; do not hard-code Unix-only paths.
- Commands that do not require execution should remain usable even when Docker is unavailable.

### Reliability

- Catalog ordering must be deterministic.
- Repeated `start` operations must not destroy user work.
- Reset must be scoped to one challenge workspace.
- SQLite writes must be transactional.
- A failed or timed-out container must be cleaned up.

### Privacy

- No account or telemetry is required.
- No challenge code or learner files are uploaded by PatchLab.
- No host secrets or environment variables are passed to the container.

### Security

- Apply the controls in `SECURITY_GUIDELINES.md`.
- Treat all learner code and any future externally sourced challenge content as untrusted.
- The v0.1 local evaluation result is not tamper-proof.

### Maintainability

- Keep CLI parsing, core logic, storage, challenge data and runner integration in separate modules.
- Test business logic without requiring Docker wherever practical.
- Use type hints for public interfaces and clear error types.

## 10. Acceptance criteria for v0.1

A release candidate is acceptable only when:

1. A clean environment can install PatchLab from the project instructions.
2. `doctor`, `setup`, `list`, `show`, `start`, `hint`, `check`, `reset` and `progress` behave as documented.
3. All five challenges have valid manifests and complete learner content.
4. Starting a challenge does not expose trusted tests or reference solutions in the learner workspace.
5. A successful solution passes; a known incorrect solution fails with readable feedback.
6. Timeouts and Docker failures produce a clear status and clean up resources.
7. Path traversal and symlink-based workspace escape tests are rejected.
8. Tests cover unit, CLI, integration and security-sensitive behaviour.
9. CI runs lint and tests on pull requests.
10. README, contribution guide, security policy and licence are present.

## 11. Product success measures

For the first release, measure product quality rather than popularity:

- All five bundled challenges can be completed using the documented workflow.
- A clean installation succeeds on the supported operating systems.
- Core tests pass consistently in CI.
- No known issue allows reset or workspace management to affect paths outside PatchLab's workspace root.
- A new contributor can add or improve a challenge by following the authoring guide without changing core engine code.

## 12. Assumptions and risks

- Users have a supported Python installation.
- Docker setup is an explicit prerequisite for evaluation, but not for browsing challenge metadata.
- Initial image preparation may require internet access; subsequent local checks should not.
- Docker container isolation reduces risk but is not a perfect security boundary against kernel or runtime vulnerabilities.
- Community challenge contributions require human review before inclusion in the executable bundled library.

## 13. Release boundary

The v0.1 release is a single-user local tool. Online accounts, hosted grading, arbitrary downloaded packs, plugin loading and additional language runners require separate product and security review before implementation.
