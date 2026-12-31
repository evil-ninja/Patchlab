# Local Docker runner security

## Approved environment and image

The reviewed target is Windows with Docker Desktop using the WSL 2 Linux
backend. The adapter checks the local Docker endpoint, Linux daemon, WSL 2
kernel on Windows, default seccomp and reported resource-limit support. It
refuses execution when these checks fail. A local Unix socket is also accepted
for Linux integration testing.

The build context is shipped in the Python package. The base is the official
`python:3.13-slim-trixie` image pinned to the verified OCI index digest
`sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f`.
The digest was checked against the registry response body. Its Linux AMD64 and
ARM64 manifests identify Python 3.13.18. The source is the
[official Python image](https://hub.docker.com/_/python) and Docker Hub registry.

`requirements.txt` pins pytest and its Linux dependencies with SHA-256 wheel
hashes checked against [PyPI](https://pypi.org/project/pytest/9.2.0/).
The image is built locally. `prepare_image()` records the resulting local image
ID and a fingerprint of the packaged build context. The adapter verifies the
ID and context label before running with `--pull=never`. The actual local ID
depends on the platform and build. Record verified IDs during release testing.
The local ID is an image content identifier, not a published registry digest.

## Image conflicts

The Dockerfile, requirements and entry script use LF line endings. PatchLab
converts CRLF to LF before both hashing and staging these three text files.
Other content changes still produce a different fingerprint.

If setup reports a conflicting tag, inspect the local image with
`docker image inspect patchlab-python-runner:0.1.0`. Compare its ID and
`org.patchlab.runner.context` label with the build you intend to use.
An older CRLF build can have a different label. Have the image owner verify
its origin and preserve any needed image under a separate tag before freeing
the PatchLab tag. Then run `patchlab setup` and `patchlab doctor`.
Editing the cache to accept a different image defeats the identity check.

## Execution controls

The fixed argument list is in `runners/docker.py`. Runs use no network,
read-only root and bind mounts, no capabilities, no new privileges, UID/GID
65532, private IPC without `/dev/shm`, and no Docker log driver. Limits are
256 MiB memory including swap, one CPU, 64 processes, 32 MiB temporary storage,
and 64 KiB combined output. The host deadline includes Docker startup and uses
the manifest timeout, capped at 30 seconds. Docker's default security profiles
remain in effect. See the [Docker run reference](https://docs.docker.com/reference/cli/docker/container/run/).

Only the validated workspace and a separately staged copy of the bundled
trusted tests are mounted. Both are read-only. Links, junctions, hard-linked
files and special files in the workspace are rejected. Recursive bind mounts
are disabled. The adapter uses an empty Docker client configuration to avoid
automatically injecting configured proxy variables. See the
[Docker bind mount](https://docs.docker.com/engine/storage/bind-mounts/) and
[proxy configuration](https://docs.docker.com/engine/cli/proxy/) references.

The Docker client is invoked with argument arrays and no shell. Output is
bounded and control characters are filtered. A uniquely named container is
removed after each attempt, including timeout and interruption. Cleanup failure
is reported. No challenge code is executed on the host.

The CLI logs the challenge ID, result category and elapsed time to the local
terminal. It does not log learner source or captured test output in that
metadata event.

## Limitations and verification

Docker shares the Linux kernel with containers. The controls reduce exposure
and cannot guarantee isolation against kernel or runtime vulnerabilities.
Local results are not tamper-proof. Path checks cannot eliminate races caused
by a separate hostile process modifying host files during a run. The Docker
daemon and local account remain trusted.

Run `python -m pytest -m docker` on the approved Docker Desktop environment
to build the image and exercise the restricted runner. The integration test
uses a temporary synthetic challenge and leaves the locally built runner image
available for reuse. Docker-dependent tests skip when the CLI or daemon is
unavailable. An unsupported security configuration fails the test.

## Local verification

On 2026-12-25, the integration test passed on Windows with Docker Desktop
4.103.0, Docker Engine 29.10.2 and WSL 2 kernel
`6.18.58.1-microsoft-standard-WSL2`. The daemon reported the built-in seccomp
profile. The locally built Linux AMD64 runner had image ID
`sha256:3ae39cd6a3c5fe3cd536da277afedb0cf8939a2191d1c371e73bf372f0c56a2f`.
Its build-context fingerprint was
`a302fdc0acee9f9e785925f5f569b44c964fe15ccd53a05558a3e3ca6a1295c6`.
The test covered passing and failing tests, read-only mounts, network isolation,
non-root execution, timeout and container cleanup. The
[hosted Linux Docker integration job](https://github.com/evil-ninja/Patchlab/actions/runs/51762652273)
also passed. macOS Docker execution and image IDs from other builds remain
unverified.
