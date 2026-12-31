# v0.1 release checklist

This checklist records the release gates. The owner must review it before
publishing or tagging a release.

- [ ] Owner reviews the implementation, security controls and challenge content.
- [ ] Review the administrator exception against the repository security policy.
  Administrators can push directly to main. Other contributors require a
  code-owner review and the configured quality and Docker checks.
- [x] Private vulnerability reporting is enabled on GitHub.
- [x] Clean Windows installation and complete CLI journey verified locally.
- [x] Docker integration and security tests pass on Windows with Docker Desktop
  and WSL 2.
- [x] Verify clean wheel installation on Linux, Windows and macOS.
- [x] Run Docker integration and security checks on Linux.
- [ ] Run the Docker challenge workflow on macOS.
- [x] CI passes on a clean pull request, including the required Docker job.
- [x] Runner base image digest and dependency pins checked against their sources.
- [x] Check the Apache 2.0 license text and review the draft release notes.
- [ ] Owner approves the release and any publication, tag or merge separately.

## Current verification

The [Phase 8 run](https://github.com/evil-ninja/Patchlab/actions/runs/52991336927)
passed all ten jobs at `175ace3`. Clean wheel installation ran on Python 3.11
on Linux, Windows and macOS. Docker integration ran on Linux. On Windows
with Docker Desktop and WSL 2, all 140 tests passed with Docker required,
and all six installed CLI diagnostics passed.

The repository license matched the Apache Foundation text after whitespace
normalization. The draft release notes contain the Dockerfile's pinned digest.
The package still reports 0.1.0. A 0.1.1 release requires separate approval.

## Original v0.1 verification

Windows with Docker Desktop and WSL 2 has been tested locally. The
[hosted run](https://github.com/evil-ninja/Patchlab/actions/runs/51762652273)
passed all eight quality jobs on Windows, Linux and macOS, and the Docker
integration job on Linux. The run verified Python 3.11 on all three platforms.
The macOS jobs covered quality checks only at that time.
The owner authorized publication after the local verification report.

The [post-release pull request](https://github.com/evil-ninja/Patchlab/pull/1)
passed all ten jobs, including clean-wheel installation and Docker integration,
in the [hosted run](https://github.com/evil-ninja/Patchlab/actions/runs/51808297921).
The new clean-wheel job is not yet a required protection check. The owner can
review that setting separately.

The final Windows Python 3.14 run passed 132 tests with Docker required.
Clean installation and the installed CLI journey also passed.
Clean Windows Python 3.12 and 3.13 environments each passed 130 non-Docker
tests. The hosted quality matrix also passed on Python 3.11.

## Dependency and workflow provenance

On 2026-12-31 the SHA-256 of the OCI index returned by Docker Hub for
`library/python` matched the digest in the [Dockerfile](../src/patchlab/data/runner/python/Dockerfile).
The version-specific [PyPI JSON API](https://docs.pypi.org/api/json/) listed
non-yanked wheels for all 19 constrained packages and the pinned setuptools
build backend. All five hashes in the [runner requirements](../src/patchlab/data/runner/python/requirements.txt)
matched published wheels. These checks establish artifact identity and
availability at review time. Platform testing is tracked separately.

The exact versions in `constraints.txt` were resolved and checked in a clean
Windows environment. Review them when updating dependencies. The runner's
base digest and hashed requirements are documented in the
[runner guide](runner-security.md).

The workflow action commits were resolved from the official repositories'
`v6` tags using `git ls-remote` on 2026-12-25.

- [actions/checkout](https://github.com/actions/checkout) uses
  `d23441a48e516b6c34aea4fa41551a30e30af803`.
- [actions/setup-python](https://github.com/actions/setup-python) uses
  `ece7cb06caefa5fff74198d8649806c4678c61a1`.

The [Apache 2.0 license text](https://www.apache.org/licenses/LICENSE-2.0.txt)
was obtained from the Apache Software Foundation. The owner selected this
license for the project.
