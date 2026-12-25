# PatchLab v0.1 — Minimum Viable Product

**Status:** Product baseline for the first public release  
**Product:** PatchLab  
**Tagline:** Learn. Debug. Test. Build. Contribute.

## 1. Product in one sentence

PatchLab is a local-first command-line tool that lets learners practise real software-engineering tasks by editing small, realistic codebases, running trusted checks in a restricted Docker container, and tracking progress locally.

## 2. The user problem

Students often learn programming by writing isolated programs, but real development also involves reading unfamiliar code, reproducing bugs, debugging, writing regression tests, handling files and maintaining existing software. PatchLab provides repeatable practice for those activities.

## 3. Target users

- Beginners who need guided, small challenges.
- Students who want practical project experience.
- Junior developers who want to practise debugging and testing.
- Experienced developers who want to author challenges, improve the engine or contribute language support later.

## 4. Exact v0.1 scope

| Area | Included in v0.1 |
|---|---|
| Interface | CLI only |
| Supported challenge language | Python only |
| Challenge library | Five bundled challenges, spanning beginner to advanced |
| Discovery | List and show challenge details |
| Workspace | Create, preserve and reset a separate learner workspace |
| Learning support | Progressive, locally stored hints |
| Evaluation | Run the bundled trusted test suite against the learner's workspace |
| Isolation | Restricted local Docker container |
| Progress | Local SQLite attempts and completion state |
| Setup | Environment check and one-time runner image preparation |
| Quality | Automated tests, packaging, documentation and GitHub CI |

### Required commands

```text
patchlab doctor
patchlab setup
patchlab list
patchlab show <CHALLENGE_ID>
patchlab start <CHALLENGE_ID>
patchlab hint <CHALLENGE_ID> --level <1|2|3>
patchlab check <CHALLENGE_ID>
patchlab reset <CHALLENGE_ID> [--yes]
patchlab progress
```

### Five initial challenges

| ID | Challenge | Level | Main skill |
|---|---|---|---|
| PY-001 | Fix the calculator | Beginner | Debugging and functions |
| PY-002 | Validate order quantities | Beginner | Input validation and exceptions |
| PY-003 | Repair a CSV reader | Intermediate | File handling and edge cases |
| PY-004 | Add a regression test | Intermediate | Test design and regression prevention |
| PY-005 | Fix stale cache behaviour | Advanced | State management and debugging |

Each challenge must include a problem description, starter files, trusted tests, three progressive hints and a reference solution. Reference solutions and trusted tests must not be copied into the learner's writable workspace.

## 5. Definition of done

A first-time user can:

1. Install PatchLab in a supported Python environment.
2. Run `patchlab doctor` and understand any missing prerequisite.
3. Prepare the approved local runner using `patchlab setup`.
4. List and inspect the five built-in challenges.
5. Start a challenge and receive an independent working copy.
6. Edit the copied files in their own editor.
7. Request hints without exposing the reference solution.
8. Run `patchlab check` and receive a clear pass/fail result.
9. See attempts and completion state in `patchlab progress`.
10. Reset only the selected PatchLab workspace after an explicit confirmation.

The release is not complete until automated tests cover the core workflow, security-sensitive path handling, Docker command construction and failure cases.

## 6. Out of scope for v0.1

- Web UI, browser dashboard or mobile application.
- User accounts, cloud sync, leaderboard or hosted grading.
- AI-generated hints or solutions.
- Arbitrary third-party challenge downloads or executable plugins.
- C++, JavaScript, Java, SQL or other language runners.
- Git hosting, pull-request automation or remote execution.
- Anti-cheat or tamper-proof scoring.

## 7. Non-negotiable design constraints

- Challenge code is untrusted input.
- Only bundled, reviewed challenges are executable in v0.1.
- Challenge metadata never supplies arbitrary shell commands, Docker flags, image names or host paths.
- PatchLab's source directory, home directory, Docker socket and host secrets are never mounted into a challenge container.
- A learner edits a workspace copy; the original challenge pack remains unchanged.
- The runner image is pinned to a verified digest before release; never use `latest`.
- Local results are learning feedback, not tamper-proof certification.
