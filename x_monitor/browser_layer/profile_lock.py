from __future__ import annotations

import os
from pathlib import Path


class ProfileLock:
    def __init__(self, profile_dir: str | Path):
        self.profile_dir = Path(profile_dir)
        self.lock_path = self.profile_dir / ".x-monitor-profile.lock"
        self._fd: int | None = None

    def __enter__(self):
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self._fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(self._fd, str(os.getpid()).encode("utf-8"))
        return self

    def __exit__(self, exc_type, exc, tb):
        if self._fd is not None:
            os.close(self._fd)
        try:
            self.lock_path.unlink()
        except FileNotFoundError:
            pass


def is_profile_locked(profile_dir: str | Path) -> bool:
    return (Path(profile_dir) / ".x-monitor-profile.lock").exists()
