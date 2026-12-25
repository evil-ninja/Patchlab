"""Exercise bounded process capture using harmless host processes."""

import os
import sys

from patchlab.runners.process import execute


def test_process_bounds_combined_output() -> None:
    result = execute(
        [
            sys.executable,
            "-c",
            "import sys; sys.stdout.write('x'*100000); sys.stderr.write('y'*100000)",
        ],
        timeout=10,
        output_limit=1024,
        environment=dict(os.environ),
    )
    assert result.output_limited
    assert len(result.stdout) + len(result.stderr) <= 1024


def test_process_times_out() -> None:
    result = execute(
        [sys.executable, "-c", "import time; time.sleep(10)"],
        timeout=0.2,
        output_limit=1024,
        environment=dict(os.environ),
    )
    assert result.timed_out
