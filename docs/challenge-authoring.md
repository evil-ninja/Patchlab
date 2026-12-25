# Challenge authoring

Bundled challenges are reviewed in pull requests. PatchLab does not execute
downloaded challenge packs or load plugins.

## Directory layout

Place each challenge beneath `src/patchlab/data/challenges/python/`.

```text
py-001/
  challenge.toml
  README.md
  starter/
  tests/
  hints/01.md
  hints/02.md
  hints/03.md
  reference/
```

Use a unique uppercase ID such as `PY-001` in the manifest. The directory
name uses lowercase. Follow the schema in [TRD.md](../TRD.md) and the
existing manifests. The only runner value is `python-pytest`. Set a bounded
timeout appropriate to the challenge.

Explain the problem, expected behaviour and editing task in the README.
Put only learner-editable files in `starter/`. Write trusted tests covering
the defect and relevant edge cases. Provide three progressively more specific
hints without revealing the full solution. Put the working files in
`reference/`, using the same names as the files they replace.

## Review and verification

Check that the starter fails and the reference passes through the approved
Docker runner. Add tests for invalid inputs and preservation of existing
behaviour. Review all content and dependencies for security and privacy.
Never execute challenge code directly on the host.

Run `python -m pytest -m docker -q` and the quality checks in
[CONTRIBUTING.md](../CONTRIBUTING.md). If a new asset type is needed, update
package data and verify the built wheel includes it. Keep references and tests
out of learner workspaces.
