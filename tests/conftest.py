"""Shared prerequisites for Docker integration tests."""

import os
import shutil

import pytest

from patchlab.runners import docker


@pytest.fixture(scope="session")
def docker_available() -> None:
    """Skip locally without Docker, and fail when CI requires it."""
    reason = None
    if shutil.which("docker") is None:
        reason = "Docker CLI is unavailable."
    else:
        endpoint = docker._local_endpoint()
        version = docker._invoke(["version", "--format", "{{json .Server}}"], endpoint=endpoint)
        if version.returncode or version.timed_out:
            reason = "The local Docker daemon is unavailable."
    if reason:
        if os.environ.get("PATCHLAB_REQUIRE_DOCKER") == "1":
            pytest.fail(reason)
        pytest.skip(reason)
    docker._check_daemon()
