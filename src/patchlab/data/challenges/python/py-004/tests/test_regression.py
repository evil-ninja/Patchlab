"""Verify the learner's regression test against both shipping behaviours."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def test_learner_detects_boundary_defect() -> None:
    original = Path("/workspace/shipping.py").read_text(encoding="utf-8")
    assert original == (
        '"""Shipping charges for an order."""\n\n\n'
        "def shipping_cost(order_total: float) -> float:\n"
        "    return 0.0 if order_total > 50 else 5.0\n"
    ), "Leave shipping.py unchanged for this exercise."
    with tempfile.TemporaryDirectory(dir="/tmp") as temporary:
        directory = Path(temporary)
        shutil.copyfile("/workspace/test_shipping.py", directory / "test_shipping.py")
        shipping = directory / "shipping.py"
        for implementation, expected in ((original, 1), (original.replace("> 50", ">= 50"), 0)):
            shipping.write_text(implementation, encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-m",
                    "pytest",
                    "-c",
                    "/dev/null",
                    "--noconftest",
                    "-p",
                    "no:cacheprovider",
                    "-q",
                    "test_shipping.py",
                ],
                cwd=directory,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                check=False,
            )
            assert result.returncode == expected, (
                "The learner test must fail with the original shipping rule "
                "and pass with the corrected boundary."
            )
