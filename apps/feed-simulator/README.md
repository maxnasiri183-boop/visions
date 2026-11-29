# RTSP cameras on the T4 VM

The simulator loops `feed/sample_videos/shib.mp4` and `shib2.mp4` at their original playback speed. Each publisher caches an H.264 copy under `private/simulator-cache/`. MediaMTX exposes `rtsp://rtsp:8554/shib` and `rtsp://rtsp:8554/shib2` on the existing Docker network. Both input videos and the cache are Git-ignored.

The recorder copies the incoming video track to two-second MP4 segments under `private/operator/recordings/<camera>/<session>/`. The T4 worker runs YuNet on finalized segments. The recognition worker compares detected faces with the published IRDB gallery. The live player targets eight seconds behind capture. When the worker falls behind, the recorder keeps the video and replaces queued inference with the latest segment. The UI distinguishes an unanalyzed frame from an analyzed frame containing zero faces.

Retained video is capped at 12 GiB. When the segment and preview MP4s under `recordings/` exceed `FEED_MAX_RECORDING_BYTES` (default 12 GiB), cleanup runs until they fall to `FEED_RECOVER_RECORDING_BYTES` (default 11 GiB), and recording continues. Emergency cleanup also starts below `FEED_MIN_FREE_BYTES` (8 GiB) free on the operator volume and stops at `FEED_RECOVER_FREE_BYTES` (10 GiB). Segments still awaiting or undergoing detection cannot expire, so a detector backlog can briefly exceed the cap. Override any of the four values in `private/operator-rtsp.env` and recreate the feed services; no image rebuild is needed. Each cleanup pass expires the oldest eligible recordings and their detection artifacts. Active work, pins, simulator inputs and enrollment originals are protected. If cleanup cannot keep up and free space falls below 1 GiB, capture pauses and retries automatically. Camera disconnects begin a new recording session on reconnect.

## Run on the T4 host

The cameras are the `simulator` unit (MediaMTX plus the `shib` and `shib2` publishers) and the `camera4` unit (an NVENC publisher of a recorded clip, `SIM_CAMERA4_INPUT` in `private/t4.env`). The recorder reads the camera map and run name from `private/t4.env`:

```dotenv
FEED_RUN_ID=t4-rtsp
RTSP_CAMERAS={"shib":"rtsp://rtsp:8554/shib","shib2":"rtsp://rtsp:8554/shib2","camera4":"rtsp://rtsp:8554/camera4"}
```

```sh
mkdir -p private/simulator-cache
make deploy-backend deploy-monitoring deploy-simulator deploy-camera4 deploy-feed deploy-operator
make check
```

The publishers use `SIM_FFMPEG_IMAGE` from `infra/t4/versions.env`. A changed camera map needs only `make deploy-feed`. Restarting a publisher ends that camera's recording session; the recorder reconnects and starts a new session within seconds, and a recorder restart recovers interrupted sessions in the background while capture continues.

The operator UI listens on loopback port 8092. Choose a camera in Live, or select a retained segment in Recordings. The operator dashboard in Grafana on port 13000 shows retained duration, skipped frames, disk space and cleanup state, and the provisioned alert rules cover a stalled pipeline, low disk and offline cameras.
