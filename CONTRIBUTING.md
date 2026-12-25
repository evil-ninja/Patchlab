# Contributing

Thank you for helping improve PatchLab. Changes enter the bundled library and
engine through maintainer-reviewed pull requests.

## Local development

Create and activate a Python 3.11+ virtual environment as described in the
[README](README.md). From the repository root run

```text
python -m pip install -c constraints.txt -e ".[dev]"
python -m ruff check .
python -m ruff format --check .
python -m pytest -m "not docker" -q
python -m pytest -m docker -q
```

Docker tests require a local Linux daemon with the controls in
[the runner guide](docs/runner-security.md). Set `PATCHLAB_REQUIRE_DOCKER=1`
to fail when Docker is unavailable. Never run challenge code directly on the
host.

## Submit a change

Describe the problem, the change and the checks you ran. Add regression tests
for bugs. Follow the [architecture guide](docs/architecture.md) and the
[challenge authoring guide](docs/challenge-authoring.md). Changes to the runner,
workspace handling, packaging, dependencies and workflows require careful
maintainer review.

Keep dependencies pinned and explain new ones. Run new challenge solutions
through the restricted Docker runner. Do not include credentials, private
workspace data or exploit details in public issues. Follow [SECURITY.md](SECURITY.md)
for vulnerabilities and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for conduct.

Contributions intentionally submitted for inclusion are subject to the terms
of the [Apache License 2.0](LICENSE), unless explicitly stated otherwise.
