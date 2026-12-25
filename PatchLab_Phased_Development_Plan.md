# PatchLab — Phased Development Plan

**Document type:** Development execution plan  
**Project:** PatchLab  
**Target release:** v0.1  
**Implementation approach:** One milestone at a time, with human review and approval gates  
**Audience:** Project owner and AI/Vibe Coder

---

## 1. Purpose of this document

This document controls how PatchLab is implemented. It prevents the Vibe Coder from generating the entire application in one attempt.

The Vibe Coder must:

1. Read the project specifications before changing code.
2. Implement **only the currently approved phase**.
3. Keep the implementation within that phase's scope.
4. Run the tests required for that phase.
5. Report changed files, commands run, test results, known limitations and manual review steps.
6. Stop and wait for the project owner's explicit approval before starting another phase.

A phase is not approved merely because the Vibe Coder says it is complete. The project owner reviews the code and evidence, then explicitly authorises the next phase.

## 2. Source-of-truth documents

Before development, the Vibe Coder must read the latest versions of:

- `MVP.md`
- `PRD.md`
- `TRD.md`
- `SECURITY_GUIDELINES.md`
- `VIBECODER_PROMPT.md`
- This document: `PHASED_DEVELOPMENT_PLAN.md`

If these documents conflict, the Vibe Coder must **not guess**. It must identify the conflict, explain its impact and ask the project owner to decide. Do not silently change scope or security requirements.

## 3. Global implementation rules

These rules apply to every phase.

### 3.1 Scope control

- Work on one phase only.
- Do not implement features from later phases “while you are there.”
- Do not generate the complete folder structure in advance unless the current phase requires it.
- Do not add a web interface, account system, cloud service, leaderboard, AI solution generator, arbitrary plugin system or additional language runner to v0.1.
- Do not add dependencies without explaining why they are needed.
- Prefer small, understandable modules over premature abstractions.

### 3.2 Code quality

- Use readable, typed Python where practical.
- Keep CLI presentation separate from application logic.
- Keep file-system operations behind focused functions or modules.
- Use `pathlib` for paths and parameterised SQL for database operations.
- Handle expected errors with clear user-facing messages.
- Never hide test failures, skip tests merely to get a green result, or weaken assertions to make a build pass.
- Add or update tests for every behaviour change.
- Update documentation when commands, configuration or user-visible behaviour changes.

### 3.3 Safety and security

- Treat challenge code and learner-edited files as untrusted input.
- Never execute challenge code directly on the host.
- Never run arbitrary shell commands taken from a challenge manifest.
- Never mount the PatchLab source tree, the user's home directory, credentials, Docker socket or unrelated host directories into a challenge container.
- Never use privileged containers or disable Docker security controls to make execution easier.
- Do not implement Docker execution until the dedicated execution-security phase has been approved.
- Until then, tests may use harmless fixtures and mocked runner interfaces; they must not execute challenge code on the host.
- Do not claim that Docker provides perfect isolation. Document the limits and the configured controls.
- Do not fetch or run remote challenge packs in v0.1.

### 3.4 Git and review rules

- Do not push directly to `main`.
- Use a feature branch for each phase, unless the project owner specifies another workflow.
- Do not commit, push, merge or alter repository settings without explicit authorisation.
- Do not overwrite user changes. Inspect `git status` before editing and preserve unrelated modifications.
- Never delete or reset files as a cleanup step without asking first.

### 3.5 Required stop condition

At the end of each phase, stop. Do not begin the next phase until the project owner sends an explicit instruction such as:

> Phase N approved. Begin Phase N+1 only.

Silence, a successful test run or a statement that the work is “ready” is not approval.

---

## 4. Phase overview

| Phase | Name | Main outcome | Approval required |
|---|---|---|---|
| 0 | Repository and environment inspection | Safe project baseline and implementation plan | Yes |
| 1 | Python package and CLI foundation | Installable `patchlab` command and help | Yes |
| 2 | Challenge catalog and manifest validation | List and show built-in challenge metadata | Yes |
| 3 | Workspace management | Safe start and reset of learner workspaces | Yes |
| 4 | Hints and local progress | Hints and SQLite progress tracking | Yes |
| 5 | Secure Docker runner | Controlled, isolated execution of trusted bundled tests | Yes |
| 6 | Evaluation and check command | End-to-end challenge evaluation | Yes |
| 7 | MVP integration and release readiness | Complete v0.1 workflow, documentation and CI | Yes |

The order is intentional. In particular, execution is not introduced until workspace handling and the security design have been reviewed.

---

# 5. Detailed phase specifications

## Phase 0 — Repository and environment inspection

**Goal:** Understand the existing repository and prepare a safe, minimal implementation plan. This phase is inspection and planning, not full application development.

### Scope

- Inspect repository files and `git status`.
- Read all source-of-truth documents.
- Check Python version, package manager, Git and Docker availability without changing system settings.
- Identify existing code, conventions, conflicts and missing prerequisites.
- Propose a phase-specific file structure for Phase 1.

### Deliverables

- A short environment report.
- A specification conflict / ambiguity report, or an explicit statement that none was found.
- A Phase 1 implementation plan.
- A list of commands the owner must run manually, if any.

### Tests and checks

- Confirm the current working directory and repository root.
- Confirm `git status` and report existing modifications.
- Check Python version and whether Docker is available; do not install or reconfigure tools automatically.

### Acceptance criteria

- The Vibe Coder has read every required specification.
- Existing user work is identified and preserved.
- No project code has been changed without approval.
- The Phase 1 plan is small and consistent with the documents.

### Stop and report

Provide the environment report and Phase 1 plan. Wait for approval.

---

## Phase 1 — Python package and CLI foundation

**Goal:** Create a minimal installable Python package with a working command-line entry point. Do not implement challenge loading yet.

### In scope

- Establish the `src/` package layout.
- Add or refine `pyproject.toml`.
- Configure the `patchlab` console entry point.
- Add a root CLI application using the agreed CLI library.
- Implement top-level help and a simple version command if specified by the TRD.
- Add basic unit tests for CLI startup and help output.
- Add minimal developer instructions for environment setup and local installation.

### Out of scope

- Challenge discovery or manifest parsing.
- Workspace creation.
- SQLite progress.
- Docker execution.
- Challenge evaluation.

### Expected deliverables

- Installable package in editable mode.
- `patchlab --help` works.
- A basic CLI smoke test passes.
- No unrelated generated modules or placeholder implementations for future phases.

### Required tests

- Package imports successfully.
- CLI help exits successfully.
- CLI entry point is registered and works in the project virtual environment.
- Pytest runs successfully.

### Acceptance criteria

- A developer can follow the setup instructions in a clean virtual environment.
- The `patchlab` command starts successfully.
- The CLI has no dependency on challenge content or Docker.
- Tests pass and no test has been skipped to conceal a failure.

### Stop and report

List all files created or changed, exact setup/test commands, outputs and known limitations. Wait for approval.

---

## Phase 2 — Challenge catalog and manifest validation

**Goal:** Let PatchLab discover, validate, list and display bundled challenge metadata. Do not execute challenge code.

### In scope

- Define and implement the v1 challenge manifest schema from the PRD/TRD.
- Discover only the bundled challenge directory configured by the application.
- Parse TOML safely using the supported Python standard-library parser.
- Validate required fields, field types, supported values, ID format and duplicate IDs.
- Implement `patchlab list`.
- Implement `patchlab show <CHALLENGE_ID>`.
- Add the initial five challenge metadata files only if the documents require them at this stage; do not create executable challenge code unless explicitly needed for display.
- Return clear errors for malformed or invalid manifests.

### Out of scope

- Running tests or challenge code.
- Creating learner workspaces.
- Docker integration.
- User accounts or online catalogues.

### Required tests

- Valid manifest is accepted.
- Missing required field is rejected.
- Incorrect field type is rejected.
- Unsupported schema version is rejected.
- Invalid difficulty or runner identifier is rejected.
- Duplicate challenge ID is detected.
- Missing or malformed TOML produces a clear error, not a crash with an unexplained traceback.
- `list` displays valid challenges and handles an empty catalogue.
- `show` works for a known ID and reports an unknown ID clearly.

### Acceptance criteria

- Only valid, bundled challenge metadata is displayed.
- Ordering is deterministic.
- No manifest-provided shell command is executed or interpreted.
- Catalog logic can be tested without invoking the terminal UI.

### Stop and report

Show sample `list` and `show` output, test results and any validation decisions. Wait for approval.

---

## Phase 3 — Workspace management

**Goal:** Give each learner a separate working copy of a challenge, while preserving the original bundled challenge files.

### In scope

- Define a platform-aware PatchLab data/workspace location.
- Implement safe workspace creation for `patchlab start <CHALLENGE_ID>`.
- Copy only approved starter files into a dedicated workspace.
- Prevent accidental overwrite when a workspace already exists.
- Display the workspace path and next instruction to the learner.
- Implement `patchlab reset <CHALLENGE_ID>` with an explicit confirmation or safe refusal when the target is ambiguous.
- Validate paths and reject traversal or paths that resolve outside the intended workspace root.

### Out of scope

- Executing learner code.
- Docker runner implementation.
- Progress database beyond the minimum workspace state needed for safe operation.

### Required tests

- Starting a known challenge creates the expected workspace and files.
- Starting an unknown challenge fails safely.
- Starting an already-started challenge does not silently overwrite changes.
- Editing workspace files does not modify bundled originals.
- Reset affects only the selected challenge workspace.
- Path traversal inputs are rejected.
- Symlink/path edge cases are handled safely where supported.
- Read-only or unavailable storage locations produce a clear error.

### Acceptance criteria

- Original challenge files remain unchanged after learner edits.
- Workspace paths are deterministic and confined to PatchLab's workspace root.
- No destructive reset occurs without the required confirmation.
- Tests use temporary directories and do not touch real user files.

### Stop and report

Provide a before/after workspace example, explain reset behaviour, show test results and identify platform-specific limitations. Wait for approval.

---

## Phase 4 — Hints and local progress tracking

**Goal:** Add guided hints and persistent local learner progress without introducing accounts or network services.

### In scope

- Implement `patchlab hint <CHALLENGE_ID> --level <N>`.
- Validate hint levels and read only the selected challenge's bundled hint files.
- Implement a small SQLite progress store in the application data directory.
- Track challenge status, attempt count and relevant timestamps as specified by the PRD.
- Implement `patchlab progress`.
- Use database migrations or a documented schema-version approach appropriate for the small v0.1 database.
- Use parameterised SQL statements.

### Out of scope

- Cloud synchronisation.
- User profiles, analytics or leaderboards.
- Automatic challenge checking; that is Phase 6.

### Required tests

- Valid hint levels display the correct hint.
- Invalid or missing hints produce a helpful message.
- Progress database is created automatically.
- Progress survives closing and reopening the application.
- Unknown challenge IDs are handled safely.
- SQL values are passed as parameters, not interpolated into SQL strings.
- Database errors do not corrupt unrelated files.

### Acceptance criteria

- PatchLab works without an online account or network connection.
- Progress is stored only in PatchLab's application data directory.
- The CLI accurately displays stored status and attempts.

### Stop and report

Show example hint and progress output, describe the database schema and migration approach, and provide test results. Wait for approval.

---

## Phase 5 — Secure local Docker runner

**Goal:** Implement the controlled execution boundary. This is the most security-sensitive phase and requires explicit review before and after implementation.

### Preconditions

- Phase 3 workspace isolation is approved.
- The security guidelines have been read and converted into an implementation checklist.
- The owner has confirmed the supported Docker environment and runner image strategy.
- The Vibe Coder has presented the exact container configuration for review before implementing it.

### In scope

- Define a narrow runner interface independent of Docker-specific details.
- Implement a Docker adapter that uses a fixed, application-controlled command and argument list.
- Use only an approved, pinned runner image; document how it is built and updated.
- Mount the learner workspace at a fixed container path with only the required permissions.
- Mount trusted bundled evaluation tests read-only and separately from learner-writable files.
- Use a non-root container user.
- Disable networking.
- Use a read-only container root filesystem with an explicitly limited temporary writable area if needed.
- Drop Linux capabilities and enable `no-new-privileges`.
- Apply memory, CPU, PID, execution-time and output-size limits.
- Ensure the container is removed after completion or timeout.
- Capture exit status and bounded stdout/stderr.
- Handle Docker unavailable, image missing, timeout and container failure cases clearly.

### Out of scope

- Privileged containers.
- Docker socket mounted inside the container.
- Host home directory or PatchLab source mounted into the container.
- Arbitrary commands or image names from challenge manifests.
- Remote challenge downloads.
- Claims of perfect sandbox security.

### Required tests

Use mocked Docker calls for most unit tests, plus dedicated integration tests on a supported Docker host.

- Runner builds the expected fixed argument list.
- `shell=False` or equivalent argument-list execution is used.
- Manifest input cannot add host paths, Docker flags, image names or commands.
- Learner workspace is the only intended writable host mount.
- Trusted tests are mounted read-only.
- No Docker socket, home directory, credentials or PatchLab source is mounted.
- Network is disabled and resource limits are present.
- Timeout triggers container cleanup.
- Excessive output is bounded.
- Docker unavailable and image unavailable errors are handled.
- A harmless integration challenge runs successfully inside the container.
- A challenge cannot modify the bundled original files or trusted test files.

### Acceptance criteria

- The runner configuration matches the approved security guidelines.
- No challenge code executes directly on the host.
- No arbitrary command execution is controlled by challenge metadata.
- Security tests and Docker integration tests pass on the supported environment.
- Remaining Docker isolation limitations are documented honestly.

### Stop and report

Provide the exact Docker invocation/configuration, mount table, security controls, test output and known limitations. Do not proceed until the project owner explicitly approves this security-sensitive phase.

---

## Phase 6 — Evaluation and `check` command

**Goal:** Run the trusted evaluation suite inside the approved runner and report whether the learner has completed a challenge.

### In scope

- Implement `patchlab check <CHALLENGE_ID>`.
- Resolve the challenge and its current learner workspace.
- Run only the approved runner associated with the challenge.
- Run trusted tests that are not writable by the learner.
- Translate runner output and exit status into a structured result.
- Distinguish passed, failed, timed out, runner unavailable and invalid setup states.
- Save attempts and completion status in SQLite.
- Make repeated checks safe and deterministic.

### Out of scope

- Hidden remote test services.
- Online score submission.
- AI-based grading.
- Running arbitrary user-supplied test commands.

### Required tests

- Passing solution is reported as completed.
- Failing solution is reported as incomplete with useful bounded output.
- Timeout and runner errors are not reported as ordinary test failures.
- Learner modifications to workspace tests do not alter the trusted evaluation suite.
- A successful check updates progress correctly.
- A failed check increments attempts without marking the challenge completed.
- Repeated checks do not create duplicate or inconsistent progress records.
- Unknown challenge and missing workspace errors are handled.

### Acceptance criteria

- The end-to-end check flow uses only the approved Docker runner.
- Result status and progress records agree.
- Learners receive actionable feedback without exposing unintended host data.

### Stop and report

Demonstrate one passing and one failing challenge, show progress before and after checks, provide test results and wait for approval.

---

## Phase 7 — MVP integration, documentation and release readiness

**Goal:** Verify the complete v0.1 journey and prepare the public repository for an initial release.

### In scope

- Integrate all approved CLI commands: `doctor`, `setup`, `list`, `show`, `start`, `hint`, `check`, `reset` and `progress`.
- Add the five agreed bundled Python challenges with instructions, starter code, hints and trusted tests.
- Ensure the runner setup process is documented and repeatable.
- Add unit, CLI, integration and security test coverage appropriate to v0.1.
- Configure GitHub Actions for supported Python versions and code-quality checks.
- Add or finalise README, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY and architecture documentation.
- Verify package installation from a clean environment.
- Prepare release notes and a known-limitations list.

### Out of scope

- New product features not in the approved MVP.
- Web dashboard or online services.
- New language runners.

### Required tests and checks

- Clean environment installation works.
- `patchlab doctor` accurately reports prerequisites.
- `patchlab setup` prepares the approved runner image or reports a clear failure.
- All five challenges can be discovered and displayed.
- At least one full challenge can be started, edited, checked, completed and seen in progress.
- Reset affects only the selected workspace.
- All unit and CLI tests pass.
- Docker integration and security tests pass on the supported platform.
- CI passes on a clean pull request.
- Documentation commands have been checked against the actual CLI.

### Acceptance criteria

- A new user can follow the README from installation to a completed challenge.
- The full MVP workflow works on the declared supported platforms/configurations.
- No critical or high-severity known security issue is left unaddressed without an explicit documented decision by the owner.
- All tests and known limitations are reported truthfully.
- The owner has reviewed the release checklist.

### Stop and report

Provide a release-readiness report. Do not publish a package, create a GitHub release, tag a release or merge to `main` without explicit approval.

---

# 6. Mandatory end-of-phase report format

At the end of every phase, the Vibe Coder must use this report format:

```text
PATCHLAB — PHASE [N] REPORT

1. Phase goal
   What this phase was supposed to deliver.

2. Work completed
   Each implemented item and its behaviour.

3. Files created or modified
   List every path and why it changed.

4. Tests and checks executed
   Exact commands, not summaries only.

5. Results
   Passed / failed / skipped, with the reason for every skip.

6. Manual verification
   Exact steps the project owner should perform.

7. Security and data handling
   Relevant risks, protections and any limitations.

8. Known issues
   Bugs, incomplete work, assumptions and technical debt.

9. Scope confirmation
   Confirm that no later-phase features were implemented.

10. Git status
    Current branch and whether files are modified/untracked.

11. Recommendation
    Ready for owner review, or blocked.

STOP. Do not begin the next phase until explicitly approved.
```

The report must never claim a test passed unless the command was actually run and its result was observed.

# 7. Project-owner review checklist

Use this checklist before approving each phase:

- [ ] The implementation matches the current phase's scope.
- [ ] No unapproved features were added.
- [ ] I understand the files and main design decisions.
- [ ] Tests were run and the evidence is included.
- [ ] Failures and skipped tests are explained.
- [ ] No unrelated files or my existing changes were overwritten.
- [ ] Security requirements for this phase were followed.
- [ ] Manual verification steps work on my machine.
- [ ] Documentation matches the implementation.
- [ ] I explicitly approve the next phase.

If any item is not satisfied, ask for corrections within the current phase. Do not advance the phase number.

# 8. Copy-paste control prompt for the Vibe Coder

Use this prompt at the start of the project and again whenever beginning a new phase. Replace `[N]` with the phase number you are authorising.

```text
You are implementing PatchLab, an open-source, local-first Python CLI.

Read these project documents before making changes:
- MVP.md
- PRD.md
- TRD.md
- SECURITY_GUIDELINES.md
- VIBECODER_PROMPT.md
- PHASED_DEVELOPMENT_PLAN.md

CURRENTLY AUTHORISED PHASE: [N]

Strict instructions:
1. Implement only Phase [N] from PHASED_DEVELOPMENT_PLAN.md.
2. Do not implement or scaffold later phases unless the current phase explicitly requires a minimal interface for them.
3. Do not expand the MVP or add unrequested features.
4. Preserve existing user files and inspect git status before editing.
5. Do not commit, push, merge, publish, or modify repository settings.
6. Follow SECURITY_GUIDELINES.md. Never execute challenge code on the host.
7. Do not weaken tests, security controls or validation to make the task appear complete.
8. Run the exact tests required by the current phase and report their real results.
9. If a specification conflict, missing prerequisite or security ambiguity blocks implementation, stop and ask me instead of guessing.
10. At completion, provide the mandatory end-of-phase report from PHASED_DEVELOPMENT_PLAN.md.
11. After the report, STOP and wait for my explicit approval. Do not start the next phase automatically.

First state which phase is authorised and summarise its scope. Then inspect the repository. Do not begin implementation until you have confirmed that the current repository state is safe to modify.
```

# 9. Approval messages the project owner can use

**Approve the next phase:**

> Phase [N] reviewed and approved. Begin Phase [N+1] only, following PHASED_DEVELOPMENT_PLAN.md. Do not implement any later phase.

**Request fixes in the current phase:**

> Do not advance. Fix only the issues listed below within Phase [N]. Re-run the relevant tests and provide an updated phase report.

**Pause work:**

> Stop implementation. Do not modify files. Summarise the current repository state and any uncommitted changes.

---

# 10. Final rule

**One phase → implementation → tests → report → human review → explicit approval → next phase.**

PatchLab is not complete because an AI coding tool generated many files. It is complete when each part is understood, tested, reviewed and safe to build upon.
