"""Build and verify a non-editable wheel in a temporary environment."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKS = {
    "py-001": ("calculator.py", "test_calculator.py"),
    "py-002": ("orders.py", "test_orders.py"),
    "py-003": ("inventory.py", "test_inventory.py"),
    "py-004": ("shipping.py", "test_regression.py"),
    "py-005": ("price_cache.py", "test_price_cache.py"),
}
RUNNER_FILES = ("Dockerfile", "requirements.txt", "runner_entry.py")


def required_resources() -> set[str]:
    """List the files needed by the installed CLI and runner."""
    paths = {f"patchlab/data/runner/python/{name}" for name in RUNNER_FILES}
    for pack, (source, test) in PACKS.items():
        prefix = f"patchlab/data/challenges/python/{pack}"
        paths.update(
            f"{prefix}/{name}"
            for name in (
                "challenge.toml",
                "README.md",
                "hints/01.md",
                "hints/02.md",
                "hints/03.md",
                f"starter/{source}",
                f"reference/{'test_shipping.py' if pack == 'py-004' else source}",
                f"tests/{test}",
            )
        )
        if pack == "py-004":
            paths.add(f"{prefix}/starter/test_shipping.py")
    return paths


def inspect_wheel(wheel: Path) -> None:
    """Reject a corrupt wheel or one missing required package data."""
    with zipfile.ZipFile(wheel) as archive:
        bad_file = archive.testzip()
        if bad_file:
            raise ValueError(f"Corrupt wheel member: {bad_file}")
        missing = required_resources() - set(archive.namelist())
    if missing:
        raise ValueError("Wheel is missing resources: " + ", ".join(sorted(missing)))


def run(
    arguments: list[str], *, cwd: Path, env: dict[str, str], allowed: tuple[int, ...] = (0,)
) -> subprocess.CompletedProcess[str]:
    """Run a command without a shell and retain output for failures."""
    result = subprocess.run(
        arguments, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", check=False
    )
    if result.returncode not in allowed:
        raise RuntimeError(
            f"{arguments[0]} exited {result.returncode}\n{result.stdout}\n{result.stderr}"
        )
    return result


def verify_diagnostics(output: str) -> None:
    """Allow missing Docker prerequisites but require a working CLI and data path."""
    for label in (
        "PatchLab",
        "Python",
        "Application data",
        "Docker CLI",
        "Docker daemon",
        "Runner image",
    ):
        match = re.search(rf"^(OK|FAIL)  {label}  ", output, re.MULTILINE)
        if not match:
            raise RuntimeError(f"Installed doctor omitted {label}.")
        if label in ("PatchLab", "Python", "Application data") and match[1] != "OK":
            raise RuntimeError(f"Installed doctor failed {label}.\n{output}")


def main() -> None:
    """Build from a clean copy, inspect the wheel and exercise the installed CLI."""
    env = os.environ.copy()
    for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        env.pop(key, None)
    env["PYTHONUTF8"] = "1"
    with tempfile.TemporaryDirectory(prefix="patchlab-packaging-") as temporary:
        work = Path(temporary).resolve()
        if work.is_relative_to(ROOT):
            raise RuntimeError("Set the temporary directory outside the repository.")
        project = work / "project"
        project.mkdir()
        for name in ("pyproject.toml", "README.md", "LICENSE", "constraints.txt"):
            shutil.copy2(ROOT / name, project / name)
        shutil.copytree(
            ROOT / "src",
            project / "src",
            ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "*.pyc"),
        )
        wheels = work / "wheels"
        wheels.mkdir()
        build = run(
            [
                sys.executable,
                "-m",
                "pip",
                "wheel",
                ".",
                "--no-deps",
                "--no-cache-dir",
                "--verbose",
                "--wheel-dir",
                str(wheels),
            ],
            cwd=project,
            env=env,
        )
        log = build.stdout + build.stderr
        if "BuildBackendWarning" in log or re.search(
            r"Package ['\"]patchlab\.data\..+['\"] is absent from the .*packages.* configuration",
            log,
        ):
            raise RuntimeError("Build backend reported a package-data warning.\n" + log)
        (wheel,) = wheels.glob("*.whl")
        inspect_wheel(wheel)
        print("Wheel contents verified.")

        venv = work / "venv"
        run([sys.executable, "-m", "venv", str(venv)], cwd=work, env=env)
        scripts = venv / ("Scripts" if os.name == "nt" else "bin")
        python = scripts / ("python.exe" if os.name == "nt" else "python")
        cli = scripts / ("patchlab.exe" if os.name == "nt" else "patchlab")
        env["WIN_PD_OVERRIDE_LOCAL_APPDATA"] = str(work / "appdata")
        env["XDG_DATA_HOME"] = str(work / "data")
        env["XDG_CACHE_HOME"] = str(work / "cache")
        if sys.platform == "darwin":
            env["HOME"] = str(work / "home")
        run(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "--no-cache-dir",
                "-c",
                str(project / "constraints.txt"),
                str(wheel),
            ],
            cwd=work,
            env=env,
        )
        resource_check = (
            "import sys; from pathlib import Path; from importlib.resources import files; "
            "import patchlab; "
            "assert Path(patchlab.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()); "
            "root = files('patchlab'); "
            "assert all(root.joinpath(*p.split('/')[1:]).is_file() for p in sys.argv[1:])"
        )
        run(
            [str(python), "-I", "-c", resource_check, *sorted(required_resources())],
            cwd=work,
            env=env,
        )
        listing = run([str(cli), "list"], cwd=work, env=env)
        if not all(f"PY-{i:03}" in listing.stdout for i in range(1, 6)):
            raise RuntimeError("Installed CLI did not list all five challenges.")
        doctor = run([str(cli), "doctor"], cwd=work, env=env, allowed=(0, 3))
        verify_diagnostics(doctor.stdout)
        print("Non-editable installation, resources and list verified.")
        print(f"Doctor exit: {doctor.returncode}.")
        print(doctor.stdout.rstrip())


if __name__ == "__main__":
    main()
