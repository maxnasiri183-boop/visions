"""Research clips: one queued occurrence per clip, idempotent, checksum-verified."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path


def check(root):
    os.environ.update(OPERATOR_DATA=str(root), FEED_RUN_ID="research-test")
    from visions_feed import clips
    from visions_feed.db import connect

    (root / "clips").mkdir()
    paths = []
    for name, color in (("a", "red"), ("b", "blue")):
        path = root / "clips" / f"{name}.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s=96x96:r=10", "-t", "1", "-pix_fmt", "yuv420p", str(path)],
            check=True,
        )
        paths.append(path)
    digest = hashlib.sha256(paths[0].read_bytes()).hexdigest()
    catalog = root / "catalog.json"
    catalog.write_text(json.dumps([
        {"source_id": "subject-a", "asset_id": "a", "path": "clips/a.mp4", "sha256": digest},
        {"source_id": "subject-b", "asset_id": "b", "path": "clips/b.mp4"},
    ]))
    clips.main([str(catalog), "--speed", "4"])
    db = connect()
    rows = db.execute("SELECT * FROM occurrences ORDER BY source_id").fetchall()
    assert [(r["source_id"], r["asset_id"], r["state"], r["speed"]) for r in rows] == [
        ("subject-a", "a", "queued", 4.0), ("subject-b", "b", "queued", 4.0)
    ], [dict(r) for r in rows]
    assert rows[0]["asset_sha256"] == digest and rows[0]["frame_count"] == 10
    assert (root / rows[0]["input_path"]).is_file() and (root / rows[0]["media_path"]).is_file()

    clips.main([str(catalog)])
    assert db.execute("SELECT count(*) FROM occurrences").fetchone()[0] == 2, "registration must be idempotent"

    catalog.write_text(json.dumps([{"source_id": "s", "asset_id": "x", "path": "clips/a.mp4", "sha256": "0" * 64}]))
    try:
        clips.main([str(catalog)])
    except ValueError as error:
        assert "checksum" in str(error).lower()
    else:
        raise AssertionError("A checksum mismatch must be rejected")
    print("PASS clips: one queued occurrence per clip, idempotent, checksum verified")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp))
