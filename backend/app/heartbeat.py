"""Liveness for the worker, which serves no port: it touches a file, the probe reads its age.

`python -m app.heartbeat` exits 0 when the worker made progress recently. Standard library only,
so the probe starts fast.
"""

import os
import sys
import tempfile
import time
from pathlib import Path

MAX_AGE_SECONDS = 90


def path() -> Path:
    default = Path(tempfile.gettempdir()) / "turaq-worker.heartbeat"
    return Path(os.environ.get("TURAQ_WORKER_HEARTBEAT", default))


def beat() -> None:
    path().touch()


def alive() -> bool:
    try:
        return time.time() - path().stat().st_mtime < MAX_AGE_SECONDS
    except OSError:
        return False


if __name__ == "__main__":
    sys.exit(0 if alive() else 1)
