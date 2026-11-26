"""Hysteresis for the operator recording volume, persisted across restarts.

Cleanup runs while the volume is short of free space or the retained RTSP
video exceeds its size cap, and stops once both have recovered.
"""

import os
import shutil
import time

from .db import DATA


def recording_limits():
    cap = int(os.getenv("FEED_MAX_RECORDING_BYTES", str(12 * 1024**3)))
    recover = int(os.getenv("FEED_RECOVER_RECORDING_BYTES", str(11 * 1024**3)))
    if not 0 < recover < cap:
        raise ValueError("Recording recovery size must be below the recording cap")
    return cap, recover


def recording_bytes():
    """Total size of retained segment and preview MP4s."""
    total = 0
    pending = [DATA / "recordings"]
    while pending:
        try:
            entries = os.scandir(pending.pop())
        except FileNotFoundError:
            continue
        with entries:
            for entry in entries:
                try:
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(entry.path)
                    elif entry.name.endswith(".mp4") and entry.is_file(
                        follow_symlinks=False
                    ):
                        total += entry.stat(follow_symlinks=False).st_size
                except FileNotFoundError:
                    continue
    return total


def usage():
    """Free bytes on the operator volume and retained recording bytes, measured once."""
    return shutil.disk_usage(DATA).free, recording_bytes()


def pressure(db, free=None, used=None):
    low = int(os.getenv("FEED_MIN_FREE_BYTES", str(24 * 1024**3)))
    high = int(os.getenv("FEED_RECOVER_FREE_BYTES", str(30 * 1024**3)))
    if not 0 < low < high:
        raise ValueError("Disk recovery threshold must exceed the free-space reserve")
    cap, recover = recording_limits()
    free = shutil.disk_usage(DATA).free if free is None else free
    used = recording_bytes() if used is None else used
    previous = db.execute("SELECT active FROM retention_pressure WHERE id=1").fetchone()
    on = bool(previous and previous[0])
    active = free < (high if on else low) or used > (recover if on else cap)
    if not previous or bool(previous[0]) != active:
        db.execute(
            "INSERT OR REPLACE INTO retention_pressure VALUES(1,?,?)",
            (int(active), time.time()),
        )
    return active
