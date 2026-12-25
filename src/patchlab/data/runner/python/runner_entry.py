"""Run the fixed trusted test suite inside the restricted container."""

import sys

import pytest


def main() -> int:
    """Make learner modules importable and run the approved test location."""
    sys.path.insert(0, "/workspace")
    return int(
        pytest.main(
            [
                "-c",
                "/dev/null",
                "--rootdir=/opt/patchlab/tests",
                "--noconftest",
                "-p",
                "no:cacheprovider",
                "--disable-warnings",
                "-q",
                "/opt/patchlab/tests",
            ]
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
