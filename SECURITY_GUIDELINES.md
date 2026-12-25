# PatchLab — Security Guidelines

**Version:** 0.1  
**Applies to:** PatchLab source code, bundled challenges, local workspaces, runner images, CI and community contributions

## 1. Security objectives

PatchLab runs learner-written code. That code must be treated as untrusted, even when it is written by the local user. Security controls are intended to reduce the chance that challenge code can access host files, credentials, the PatchLab installation or other host resources.

PatchLab is a local learning tool. It is not a hardened online judge, a secure multi-tenant execution service or a tamper-proof assessment platform.

## 2. Assets to protect

- PatchLab source code and installed package files.
- Original bundled challenge content.
- Trusted evaluation tests and reference solutions.
- User files outside PatchLab.
- Local progress database and workspace data.
- Host credentials, environment variables and SSH keys.
- Docker daemon, runner image and host resources.
- GitHub repository, release credentials and CI secrets.

## 3. Threat model

Assume a challenge or learner program may intentionally or accidentally:

- Read, modify or delete files it can reach.
- Attempt directory traversal or exploit symlinks.
- Run indefinitely or consume CPU, memory, disk or processes.
- Attempt network communication.
- Spawn child processes.
- Attempt privilege escalation or container escape.
- Read environment variables, credentials or mounted files.
- Produce enormous or deceptive output.
- Attempt to manipulate local tests or local progress.

Also assume pull requests can contain malicious code or dependency changes.

## 4. Trust model

### Trusted in v0.1

- PatchLab's reviewed application code.
- The fixed runner image built/acquired from a reviewed, pinned source.
- Bundled challenge packs after maintainer review.
- The evaluator and its fixed test command.

### Untrusted in v0.1

- Learner-edited workspace files.
- Any user input used in paths or command arguments.
- Challenge metadata until it passes strict validation.
- Pull requests from contributors until reviewed and tested.

### Not supported in v0.1

- Downloading and executing arbitrary third-party challenge packs.
- Loading third-party Python plugins into the PatchLab host process.
- Running community-supplied Docker images or commands.

Do not add these capabilities without a separate threat model and security review.

## 5. Protecting the official GitHub repository

1. Keep the repository public-readable but restrict write access to maintainers.
2. Protect `main` with a GitHub ruleset or branch protection rule.
3. Require pull requests for changes to `main`; block force pushes and branch deletion.
4. Require CI status checks before merge.
5. Use `.github/CODEOWNERS` for `src/patchlab/`, runner code, workflows and security-sensitive files.
6. Require maintainer review of changes to execution, workspace and packaging code.
7. Use least-privilege GitHub Actions permissions.
8. Do not expose secrets to workflows executing code from untrusted fork pull requests.
9. Do not use `pull_request_target` to check out and execute untrusted contributor code with privileged secrets.
10. Keep dependency updates and GitHub Actions versions under review.

A public repository cannot prevent people from forking or changing their own copies. Repository rules protect the official upstream branches, not every copy of the code.

## 6. Host application rules

### 6.1 Never execute challenge code on the host

There must be no fallback that runs learner code directly with the host Python interpreter if Docker is missing or misconfigured. Fail closed with a clear message.

### 6.2 Safe process invocation

- Invoke Docker using `subprocess` argument arrays.
- Set `shell=False` explicitly.
- Never concatenate learner input into a shell command.
- Use a fixed executable, fixed runner image and fixed test command.
- Apply a host-side timeout.
- Terminate and clean up containers after timeout or interruption.
- Bound stdout and stderr capture.
- Avoid logging secrets or the full process environment.

### 6.3 Validate input

- Validate challenge IDs against a strict allow-list pattern before using them in paths.
- Validate hint levels as integers in the supported range.
- Validate manifest types, lengths, enumerated values and schema version.
- Limit manifest size before parsing. Python's TOML documentation warns that untrusted TOML can consume considerable resources; do not parse unbounded files.
- Reject unknown runner names and unsupported languages.
- Never allow manifests to define arbitrary shell commands, Docker flags, image names, host paths or environment variables.

### 6.4 Prevent path traversal

- Resolve all workspace paths and verify they remain inside the PatchLab workspace root.
- Reject `..`, absolute-path injection and invalid challenge IDs.
- Check symlinks before copy, read, reset or delete operations.
- Do not follow symlinks when recursively deleting a workspace.
- Delete only a validated, app-owned challenge workspace.
- Never let a user-provided path become the deletion target for `reset`.
- Do not overwrite an existing workspace silently.

### 6.5 Protect bundled content

- Use packaged challenge resources as immutable source material.
- Copy only starter files and learner-facing instructions into the workspace.
- Keep trusted tests and reference solutions outside the writable workspace.
- Do not mount the PatchLab source tree or package installation directory into the challenge container.

## 7. Docker execution controls

Every challenge run must use a fixed, reviewed runner image and a restrictive container configuration.

Required controls:

- No network: `--network=none`.
- Read-only container root filesystem: `--read-only`.
- Drop Linux capabilities: `--cap-drop=ALL`.
- Prevent privilege gain: `--security-opt=no-new-privileges:true`.
- Keep the default seccomp profile enabled.
- Keep AppArmor/SELinux confinement enabled where supported; do not disable it to make a challenge pass.
- Run as a non-root container user; verify that the chosen bind-mount or staging strategy still permits read access without making host files broadly writable.
- Apply memory, CPU, PID and execution-time limits.
- Use a small, bounded temporary filesystem (tmpfs) for permitted temporary writes.
- Mount the learner workspace read-only at a fixed path.
- Mount trusted tests read-only at a separate fixed path.
- Do not mount the host home directory, SSH directory, application source, Docker socket, host devices or unrelated files.
- Do not use `--privileged`, host networking, host PID namespace or broad host mounts.
- Remove the container after each run.
- Pin runner and base images by verified digest; never use `latest`.

If the required controls cannot be applied on a host, PatchLab must refuse execution and explain why. Do not silently weaken restrictions.

### Security limitation

Docker containers share the host kernel. Container isolation reduces exposure but cannot provide an absolute guarantee against kernel, runtime or configuration vulnerabilities. Rootless Docker can further reduce daemon/runtime risk where supported. Users should keep Docker and the host operating system updated. For higher-risk or multi-user execution, use a stronger VM-based or dedicated sandbox architecture and conduct a separate security review.

## 8. Local evaluation limitations

The learner's code and trusted tests run in the same container. A sufficiently malicious learner program may interfere with the test process or fake local output. This limitation is inherent to local evaluation and cannot be solved merely by mounting the test directory read-only. PatchLab's local completion state is therefore a learning aid, not a secure grade, certificate or proof of skill.

Do not advertise local results as tamper-proof. Do not use PatchLab v0.1 for high-stakes assessments or remote multi-tenant grading.

## 9. Runner image and dependencies

- Use a maintained Python base image.
- Pin the base image by digest and runner dependencies to reviewed exact versions.
- Rebuild the runner image when security updates are required.
- Keep the Dockerfile minimal; include only Python, the required test runner and the fixed runner entrypoint.
- Do not install challenge-specific arbitrary dependencies during evaluation.
- Do not allow manifests to select a container image.
- Record the source, version and digest of the approved runner image in project configuration and release notes.

## 10. Secrets and privacy

- PatchLab does not require API keys, cloud credentials or user accounts.
- Never pass host environment variables wholesale into a container.
- Do not mount credential directories.
- Do not send learner code, test output or progress to an external service.
- Do not add telemetry without a separate privacy review and clear opt-in.
- Keep local progress data in the user's application-data directory.

## 11. Community contribution security

- Review every challenge pack before it enters the bundled executable library.
- Check that paths are relative and remain within the challenge directory.
- Review starter code, tests, hints, reference solutions and dependencies.
- Do not accept arbitrary setup scripts or install hooks in challenge metadata.
- Ensure challenge tests do not require network access.
- Run new challenges in the restricted runner during review.
- Keep contribution CI permissions minimal and do not provide secrets to untrusted code.
- Treat documentation and non-executable contributions as lower risk, but still review links and embedded scripts.

## 12. Error handling and logging

- Give users concise errors and remediation steps.
- Truncate or cap captured output.
- Do not display full environment variables, credentials or sensitive absolute paths unnecessarily.
- Log challenge ID, result category and duration; avoid storing learner source by default.
- Always clean up runner containers, including after timeout and interruption.

## 13. Security test checklist

Before release, test at least:

- Manifest path traversal and oversized manifest rejection.
- Invalid runner names and injected command-like values.
- Workspace symlink escape attempts.
- Reset cannot delete a path outside the PatchLab workspace root.
- Existing workspace is not overwritten by `start`.
- Trusted tests and reference solution are absent from the writable workspace.
- Docker command contains no network, read-only root, capability drop, no-new-privileges and resource limits.
- Docker invocation has no privileged flag, host mounts, host network, host PID namespace or Docker socket mount.
- Timeout kills and cleans up the container.
- Large stdout/stderr cannot exhaust host memory.
- A challenge cannot access a host sentinel file that is not mounted.
- CI from a fork does not receive repository secrets.

## 14. Vulnerability reporting

Create a repository `SECURITY.md` with a private reporting route (for example, GitHub's private vulnerability reporting, when enabled) and a supported-version policy. Do not ask reporters to publish exploitable details in a public issue. Acknowledge and triage reports, reproduce them safely, prepare a fix, and coordinate disclosure.

## 15. Official references

- [Docker container run reference](https://docs.docker.com/reference/cli/docker/container/run/)
- [Docker security](https://docs.docker.com/engine/security/)
- [Docker rootless mode](https://docs.docker.com/engine/security/rootless/)
- [Docker seccomp](https://docs.docker.com/engine/security/seccomp/)
- [Python subprocess](https://docs.python.org/3/library/subprocess.html)
- [Python `tomllib`](https://docs.python.org/3.11/library/tomllib.html)
- [GitHub protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)
- [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)
- [GitHub CODEOWNERS](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)
- [GitHub Actions security hardening](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions)
