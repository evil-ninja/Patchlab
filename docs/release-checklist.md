# v0.1 release checklist

This checklist records the release gates. The owner must review it before
publishing or tagging a release.

- [ ] Owner reviews the implementation, security controls and challenge content.
- [ ] Owner confirms CODEOWNERS access and enables required review and branch
  protection rules on GitHub.
- [ ] Owner enables private vulnerability reporting or confirms the private
  contact route.
- [x] Clean Windows installation and complete CLI journey verified locally.
- [x] Docker integration and security tests pass on Windows with Docker Desktop
  and WSL 2.
- [ ] Complete verification on Linux and macOS.
- [ ] CI passes on a clean pull request, including the required Docker job.
- [ ] Runner image digest and dependency pins reviewed against their sources.
- [ ] License and release notes reviewed.
- [ ] Owner approves the release and any publication, tag or merge separately.

## Current verification

Windows with Docker Desktop and WSL 2 has been tested locally. Linux and macOS
workflow coverage is configured in CI and awaits a hosted run. A clean pull
request has not been created or verified from this workspace. Repository
settings remain owner actions. The owner authorized publication after the
local verification report.

The final Windows Python 3.14 run passed 132 tests with Docker required.
Clean installation and the installed CLI journey also passed.
Clean Windows Python 3.12 and 3.13 environments each passed 130 non-Docker
tests. Python 3.11 remains a hosted CI verification item.

## Dependency and workflow provenance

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
