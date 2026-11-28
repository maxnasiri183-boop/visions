"""Exercise RTSP backlog and disk cleanup using disposable media and mock remote stores."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "feed"))


def check(root):
    os.environ.update(
        OPERATOR_DATA=str(root),
        FEED_RUN_ID="disk-test",
        FEED_MIN_FREE_BYTES="24",
        FEED_RECOVER_FREE_BYTES="30",
        FEED_RETENTION_MODE="disk",
    )
    import backend
    import retention
    import rtsp
    from db import connect, initialize

    initialize()
    db = connect()
    db.execute("INSERT INTO run_totals(run_id) VALUES(?)", (rtsp.RUN,))
    assert [retention.pressure(db, v) for v in (40, 23, 25, 30)] == [
        False,
        True,
        True,
        False,
    ]
    folder = root / "recordings" / "cam" / "rtsp-session"
    folder.mkdir(parents=True)
    sample = root / "input.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=s=96x96:r=5",
            "-t",
            "1",
            "-threads",
            "1",
            str(sample),
        ],
        check=True,
    )
    for i in range(4):
        segment = folder / f"{i:09d}.mp4"
        segment.write_bytes(sample.read_bytes())
        rtsp.register(db, "cam", folder.name, segment)
        rtsp.register(db, "cam", folder.name, segment)
    rows = db.execute("SELECT * FROM occurrences ORDER BY sequence").fetchall()
    assert [r["state"] for r in rows] == ["recorded"] * 3 + ["queued"]
    assert db.execute("SELECT sum(frames) FROM recording_skips").fetchone()[0] == 15
    import json

    (root / "pinned.json").write_text(json.dumps([rows[0]["occurrence_id"]]))
    s3 = MagicMock()
    s3.get_paginator.return_value.paginate.return_value = []

    class EndPass(BaseException):
        pass

    # One low-space pass; the bytes of the first eligible segment restore free space,
    # so the pass stops there.
    with (
        patch.object(backend, "store", return_value=s3),
        patch.object(backend, "sql", return_value=MagicMock()),
        patch.object(backend, "usage", return_value=(22, 0)),
        patch.object(backend.time, "sleep", side_effect=EndPass),
    ):
        try:
            backend.expire()
        except EndPass:
            pass
    assert [bool((root / r["input_path"]).exists()) for r in rows] == [
        True,
        False,
        True,
        True,
    ]
    assert (
        db.execute("SELECT state FROM occurrences WHERE sequence=1").fetchone()[0]
        == "expired"
    )
    assert sample.is_file()

    # The recording cap triggers cleanup with ample free space and recovers below its own mark.
    segment_bytes = sample.stat().st_size
    assert retention.recording_bytes() == 3 * segment_bytes
    os.environ.update(
        FEED_MAX_RECORDING_BYTES=str(2 * segment_bytes + 1),
        FEED_RECOVER_RECORDING_BYTES=str(2 * segment_bytes),
    )
    db.execute("DELETE FROM retention_pressure")
    plenty = 10**15
    assert [
        retention.pressure(db, plenty, v)
        for v in (3 * segment_bytes, 2 * segment_bytes + 1, 2 * segment_bytes)
    ] == [True, True, False]

    with (
        patch.object(backend, "store", return_value=s3),
        patch.object(backend, "sql", return_value=MagicMock()),
        patch.object(
            backend,
            "usage",
            side_effect=lambda: (plenty, retention.recording_bytes()),
        ),
        patch.object(backend.time, "sleep", side_effect=EndPass),
    ):
        try:
            backend.expire()
        except EndPass:
            pass
    assert [bool((root / r["input_path"]).exists()) for r in rows] == [
        True,
        False,
        False,
        True,
    ]
    assert retention.recording_bytes() == 2 * segment_bytes
    assert (
        db.execute("SELECT state FROM occurrences WHERE sequence=2").fetchone()[0]
        == "expired"
    )

    # Three cameras outpace one-at-a-time expiry, so a pass expires a batch with one
    # SQL delete and stops at the recovery mark.
    for i in range(4, 10):
        segment = folder / f"{i:09d}.mp4"
        segment.write_bytes(sample.read_bytes())
        rtsp.register(db, "cam", folder.name, segment)
    rows = db.execute("SELECT * FROM occurrences ORDER BY sequence").fetchall()
    before = [r["state"] for r in rows]
    os.environ.update(
        FEED_MAX_RECORDING_BYTES=str(4 * segment_bytes + 1),
        FEED_RECOVER_RECORDING_BYTES=str(4 * segment_bytes),
    )
    remote = MagicMock()
    with (
        patch.object(backend, "store", return_value=s3),
        patch.object(backend, "sql", return_value=remote),
        patch.object(
            backend,
            "usage",
            side_effect=lambda: (plenty, retention.recording_bytes()),
        ),
        patch.object(backend.time, "sleep", side_effect=EndPass),
    ):
        try:
            backend.expire()
        except EndPass:
            pass
    after = [
        r[0] for r in db.execute("SELECT state FROM occurrences ORDER BY sequence")
    ]
    newly = [i for i, (a, b) in enumerate(zip(before, after)) if a != b]
    assert all(after[i] == "expired" for i in newly), after
    assert retention.recording_bytes() == 4 * segment_bytes, after
    assert len(newly) == 4 and newly == sorted(newly) and 0 not in newly, after
    assert after[-1] == "queued" and (root / rows[0]["input_path"]).exists()
    deletes = [
        call.args
        for call in remote.__enter__.return_value.cursor.return_value.__enter__.return_value.execute.call_args_list
        if "DELETE" in call.args[0]
    ]
    assert len(deletes) == 1 and len(deletes[0][1]) == 4, deletes
    print(
        "PASS: recorded all frames, skipped old inference, protected pins and queued work, "
        "stopped at high watermark, enforced the recording cap, expired a batch with one SQL delete"
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp))
