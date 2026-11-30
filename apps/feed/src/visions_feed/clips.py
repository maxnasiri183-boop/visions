"""Register catalog clips as recordings for offline evaluation.

Research evaluation needs exactly one occurrence per clip, matched by the
clip's SHA-256 and with frame indices that align with the clip's labels. This
command prepares each clip as a browsable recording (original plus a seekable
preview) and queues one occurrence for it, so the regular detection worker and
recognition process it like any other recording. It is idempotent: a clip that
already has a live occurrence in this run is skipped.

    python -m visions_feed.clips /data/catalog.json [--speed 4]
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

from .db import DATA, bounded_id, connect, initialize, local

RUN = os.environ.get("FEED_RUN_ID", "research")


def asset(db, entry):
    source = local(entry["path"])
    if not source.is_file():
        raise ValueError("Catalog asset is not a regular file")
    with source.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    if entry.get("sha256", checksum) != checksum:
        raise ValueError("Catalog checksum mismatch")
    existing = db.execute(
        "SELECT * FROM media_assets WHERE checksum=?", (checksum,)
    ).fetchone()
    if (
        existing
        and local(existing["input_path"]).is_file()
        and local(existing["media_path"]).is_file()
    ):
        return dict(existing)
    root = DATA / "media" / checksum
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    original = root / ("original" + source.suffix.lower())
    mp4 = root / "seek.mp4"
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        copy = Path(tmp) / original.name
        shutil.copyfile(source, copy)
        with copy.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != checksum:
                raise ValueError("Input changed during ingestion")
        probe = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-count_frames",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=nb_read_frames,width,height:format=duration",
                    "-of",
                    "json",
                    str(copy),
                ]
            )
        )
        frames = int(probe["streams"][0]["nb_read_frames"])
        duration = float(probe["format"]["duration"])
        if frames < 1 or duration <= 0:
            raise ValueError("Video has no usable frames or timeline")
        preview = Path(tmp) / "seek.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-noautorotate",
                "-i",
                str(copy),
                "-map",
                "0:v:0",
                "-an",
                "-fps_mode",
                "passthrough",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-preset",
                "veryfast",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                "-g",
                "30",
                "-movflags",
                "+faststart",
                str(preview),
            ],
            check=True,
        )
        copy.replace(original)
        preview.replace(mp4)
    db.execute(
        "INSERT OR REPLACE INTO media_assets VALUES(?,?,?,?,?,?)",
        (
            checksum,
            str(original.relative_to(DATA)),
            str(mp4.relative_to(DATA)),
            frames,
            duration,
            time.time(),
        ),
    )
    return dict(
        db.execute(
            "SELECT * FROM media_assets WHERE checksum=?", (checksum,)
        ).fetchone()
    )


def register(db, entry, speed):
    """Queue one occurrence for a catalog entry; return its ID, or None if it exists."""
    source = bounded_id(entry["source_id"])
    clip = asset(db, entry)
    existing = db.execute(
        "SELECT occurrence_id FROM occurrences WHERE run_id=? AND asset_sha256=? "
        "AND state NOT IN ('expired','expiring')",
        (RUN, clip["checksum"]),
    ).fetchone()
    if existing:
        return None
    oid = "occ-" + uuid.uuid4().hex
    with db:
        db.execute("BEGIN IMMEDIATE")
        sequence = db.execute(
            "SELECT coalesce(max(sequence),-1)+1 FROM occurrences WHERE run_id=? AND source_id=?",
            (RUN, source),
        ).fetchone()[0]
        db.execute(
            """INSERT INTO occurrences(occurrence_id,run_id,source_id,asset_id,asset_sha256,
            session_id,sequence,cycle,input_path,media_path,scheduled_at,state,frame_count,speed,
            duration_s,synthetic) VALUES(?,?,?,?,?,?,?,0,?,?,?,'queued',?,?,?,?)""",
            (
                oid,
                RUN,
                source,
                entry["asset_id"],
                clip["checksum"],
                entry.get("session_id", "clips"),
                sequence,
                clip["input_path"],
                clip["media_path"],
                time.time(),
                clip["frame_count"],
                speed,
                clip["duration_s"],
                int(entry.get("synthetic", False)),
            ),
        )
    return oid


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("catalog", type=Path, help="JSON list of {source_id, asset_id, path[, sha256]}")
    parser.add_argument("--speed", type=float, default=1.0, help="Playout speed relative to real time")
    args = parser.parse_args(argv)
    if not 0 < args.speed <= 16:
        parser.error("--speed must be in (0, 16]")
    entries = json.loads(args.catalog.read_text())
    if not isinstance(entries, list):
        raise ValueError("Catalog must be a JSON list")
    initialize()
    db = connect()
    db.execute("INSERT OR IGNORE INTO run_totals(run_id) VALUES(?)", (RUN,))
    db.execute(
        "INSERT INTO runs VALUES(?,?,NULL,'running') ON CONFLICT(run_id) DO NOTHING",
        (RUN, time.time()),
    )
    queued = [oid for entry in entries if (oid := register(db, entry, args.speed))]
    print(json.dumps({"run_id": RUN, "catalog": len(entries), "queued": len(queued)}), flush=True)


if __name__ == "__main__":
    main()
