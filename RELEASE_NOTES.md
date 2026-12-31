# PatchLab v0.1.1 (unreleased draft)

- Runner setup and verification use consistent line endings across checkouts.
- Docker diagnostics explain how to check the server and active environment.
- The daemon check rejects custom seccomp profile names that start with
  `default` or `builtin`.
- Workspace reset rejects detected mount points. Multiline hints support CRLF.
- Order and cache checks cover whole-number floats and updates to zero prices.
- Clean installation checks require working application storage even when
  Docker is unavailable.

See the [runner guide](docs/runner-security.md#image-conflicts) for existing
image conflicts. The installed package version remains 0.1.0 during review.

# PatchLab v0.1.0

PatchLab provides a local CLI for five Python maintenance challenges, with
progressive hints, restricted Docker evaluation and SQLite progress tracking.
The release includes environment diagnostics, repeatable runner
setup and contributor guidance.

## Runner

The build uses the official Python `3.13-slim-trixie` image pinned to OCI index
`sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f`.
Pytest and its runner dependencies are pinned with wheel hashes in the
packaged requirements file. See the [runner guide](docs/runner-security.md)
for verification provenance and the locally built image identity.

## Known limitations

- Docker must provide a local Linux daemon with the required security and
  resource controls. Windows uses Docker Desktop with WSL 2.
- Initial image preparation may require internet access. Subsequent checks
  use the verified local image without container networking.
- Local results are learning feedback and can be manipulated by a user who
  controls the machine. Containers share the host kernel.
- Windows Docker Desktop has been verified locally. Hosted Linux Docker
  integration and macOS quality checks passed. macOS Docker execution remains
  unverified. See the [release checklist](docs/release-checklist.md).
- The runner rejects unsafe workspace links. Concurrent hostile changes to
  host paths can still create races.
