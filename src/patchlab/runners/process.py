"""Run a process with bounded combined output and a host-side deadline."""

import os
import subprocess
import threading
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessResult:
    """Captured process output and termination information."""

    returncode: int
    stdout: bytes
    stderr: bytes
    timed_out: bool = False
    output_limited: bool = False


def execute(
    arguments: list[str], *, timeout: float, output_limit: int, environment: dict[str, str]
) -> ProcessResult:
    """Capture at most output_limit bytes across both pipes without blocking on either."""
    process = subprocess.Popen(
        arguments,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=False,
        env=environment,
    )
    assert process.stdout is not None and process.stderr is not None
    buffers = [bytearray(), bytearray()]
    lock = threading.Lock()
    overflow = threading.Event()

    def read_pipe(pipe, index: int) -> None:
        try:
            while chunk := os.read(pipe.fileno(), 4096):
                with lock:
                    remaining = output_limit - sum(map(len, buffers))
                    buffers[index].extend(chunk[:remaining])
                    if len(chunk) > remaining:
                        overflow.set()
                        return
        finally:
            pipe.close()

    threads = [
        threading.Thread(target=read_pipe, args=(pipe, index), daemon=True)
        for index, pipe in enumerate((process.stdout, process.stderr))
    ]
    for thread in threads:
        thread.start()
    deadline = time.monotonic() + timeout
    timed_out = False
    try:
        while process.poll() is None:
            if overflow.is_set():
                break
            if time.monotonic() >= deadline:
                timed_out = True
                break
            time.sleep(0.02)
    finally:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=5)
        for thread in threads:
            thread.join(timeout=1)
    return ProcessResult(
        process.returncode, bytes(buffers[0]), bytes(buffers[1]), timed_out, overflow.is_set()
    )
