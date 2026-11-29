"""Recorder restart and heartbeat: live capture keeps priority over recovery."""

import os
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock, patch


def segment(path, sample):
    path.write_bytes(sample.read_bytes())


def check(root):
    os.environ.update(OPERATOR_DATA=str(root), FEED_RUN_ID="recorder-test", FEED_RETENTION_MODE="disk")
    from visions_feed import rtsp
    from visions_feed.db import connect, initialize

    initialize()
    db = connect()
    db.execute("INSERT INTO run_totals(run_id) VALUES(?)", (rtsp.RUN,))
    sample = root / "input.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=96x96:r=5", "-t", "1", str(sample)],
        check=True,
    )

    plan = " ".join(
        r[3] for r in db.execute(
            "EXPLAIN QUERY PLAN UPDATE occurrences SET state='recorded' WHERE run_id=? AND source_id=? AND state IN ('queued','retry')",
            (rtsp.RUN, "cam"),
        )
    )
    assert "occ_waiting" in plan, plan

    # A live segment is waiting for inference when an interrupted session is recovered.
    live = root / "recordings" / "cam" / "rtsp-live"
    live.mkdir(parents=True)
    segment(live / "000000000.mp4", sample)
    rtsp.register(db, "cam", live.name, live / "000000000.mp4")
    old = root / "recordings" / "cam" / "rtsp-old"
    old.mkdir()
    (old / ".open").touch()
    for i in range(3):
        segment(old / f"{i:09d}.mp4", sample)
    rtsp.register(db, "cam", old.name, old / "000000000.mp4", queue=False)
    rtsp.recover(db, "cam", old)
    states = dict(db.execute("SELECT session_id||'/'||sequence, state FROM occurrences").fetchall())
    queued = db.execute("SELECT session_id FROM occurrences WHERE state='queued'").fetchall()
    assert [r[0] for r in queued] == ["rtsp-live"], states
    assert db.execute("SELECT count(*) FROM occurrences WHERE session_id='rtsp-old' AND state='recorded'").fetchone()[0] == 3
    assert db.execute("SELECT sum(frames) FROM recording_skips").fetchone()[0] == 15
    assert not (old / ".open").exists()

    # Recovery runs beside capture: the camera loop starts ffmpeg before recovery ends.
    other = root / "recordings" / "cam2" / "rtsp-old"
    other.mkdir(parents=True)
    (other / ".open").touch()
    segment(other / "000000000.mp4", sample)
    started = threading.Event()
    release = threading.Event()

    def slow_recover(db, camera, folder):
        release.wait(5)

    def fake_capture(db, camera, url, root):
        started.set()
        rtsp.STOP.set()

    with patch.object(rtsp, "recover", side_effect=slow_recover), patch.object(rtsp, "capture", side_effect=fake_capture):
        loop = threading.Thread(target=rtsp.camera_loop, args=("cam2", "rtsp://x"))
        loop.start()
        assert started.wait(3), "capture waited for recovery"
        release.set()
        loop.join(5)
    rtsp.STOP.clear()

    # The source heartbeat continues while registration works through a backlog.
    calls = []
    real_state = rtsp.state

    def record_state(db, service, status, detail=""):
        calls.append((time.monotonic(), service, status))
        real_state(db, service, status, detail)

    def fake_ffmpeg(args, **kwargs):
        folder = Path(args[-1]).parent
        for i in range(6):
            segment(folder / f"{i:09d}.mp4", sample)
        child = MagicMock()
        child.poll.return_value = None
        return child

    def slow_register(db, camera, session, path, queue=True):
        time.sleep(0.4)
        if path.name == "000000004.mp4":
            rtsp.STOP.set()

    with (
        patch.object(rtsp.subprocess, "Popen", side_effect=fake_ffmpeg),
        patch.object(rtsp, "register", side_effect=slow_register),
        patch.object(rtsp, "state", side_effect=record_state),
    ):
        cam3 = root / "recordings" / "cam3"
        cam3.mkdir(parents=True)
        start = time.monotonic()
        rtsp.capture(db, "cam3", "rtsp://x", cam3)
    rtsp.STOP.clear()
    beats = [t - start for t, service, status in calls if service == "source:cam3" and status == "online"]
    assert len(beats) >= 4 and beats[-1] > 1.2, beats
    print("PASS recorder: recovery keeps live work queued, capture starts before recovery, heartbeat during backlog")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp))
