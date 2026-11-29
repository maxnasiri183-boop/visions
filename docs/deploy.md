# Build, test and deploy on the T4 host

Everything runs through the root `Makefile`. The host needs Docker (snap, with the NVIDIA runtime), GNU Make, Python 3 for the checks, and Node 20 or later for the operator frontend. Docker Hub is not reachable from the host for a Node image, so the frontend is built from its lockfile on the host. Java, Gradle and the Python runtimes come from pinned images.

## Files

| File | Tracked | Contents |
|---|---|---|
| `infra/units/<unit>.yaml` | yes | One self-contained Compose file per deployable unit, with the T4 and RTSP settings built in. |
| `infra/t4/versions.env` | yes | Every image the host runs, by tag. Visions images are tagged with the commit they were built from. Its Git history is the deployment history. |
| `private/t4.env` | no | Secrets and site settings: `S3_PASSWORD`, data and model paths, run name, camera map, worker counts, UID/GID, the camera4 clip. |

| Unit | Compose project | Services | Owns |
|---|---|---|---|
| `backend` | `visions` | kafka, s3, starrocks | network `visions_default`, volumes `kafka-data`, `crop-data`, `fe-meta`, `be-data` |
| `monitoring` | `visions` | prometheus, grafana, container-monitor, gpu-monitor | `metrics-data`, `grafana-data`, `private/monitor` |
| `review` | `visions` | review, detector-gpu (profile `gpu`, on-demand job for the acceptance tools) | — |
| `simulator` | `visions-simulator` | rtsp, publish-shib, publish-shib2 | `private/simulator-cache` |
| `camera4` | `visions-simulator-camera4` | publish-camera4 | — |
| `feed` | `visions-operator-feed` | operator-feeder, operator-worker, operator-exporter, operator-soak | `private/operator` (feed.sqlite, recordings) |
| `operator` | `visions-operator` | operator-ui, recognition | `identity.sqlite` in `private/operator` |

The project, container, volume and network names are those of the earlier multi-file deployment, so switching to the unit files keeps all data.

## Commands

```sh
make test                 # deploy-model, feed, operator and detector tests
make build                # detector, Review, feed and operator images tagged with HEAD
make release              # build + pin all Visions images to HEAD in versions.env
git commit infra/t4/versions.env -m "Release <commit>"
make deploy               # every unit in dependency order, then the revision check
make check                # running host vs unit files, versions and image labels
```

Build and release need a committed tree, because images are tagged with `HEAD` (`ALLOW_DIRTY=1` overrides this for experiments). Tests run the working tree.

**One component.** Build it, edit only its line in `versions.env`, commit, and deploy its unit:

```sh
make build-feed
sed -i "s|^T4_FEED_IMAGE=.*|T4_FEED_IMAGE=visions-feed:$(git rev-parse HEAD)|" infra/t4/versions.env
git commit infra/t4/versions.env -m "Deploy feed <commit>"
make deploy-feed
```

`deploy-<unit>` refuses to start if an image is missing, recreates only services whose model changed, waits for health, and then runs `tools/check_units.py <unit>`.

**Rollback.** `make rollback UNIT=feed` restores `versions.env` from the previous commit that changed it and redeploys that unit. Omit `UNIT` to redeploy everything, or pass `TO=<commit>`. Old SHA-tagged images stay on the host. Remove them only after the newer release has been accepted. Commit the restored `versions.env` afterwards.

**Before switching deployment files** run `python3 tools/check_units.py`. It renders the service hash Compose uses to decide on recreation and explains every service that would change. Anything other than the intended change is a reason to stop.

## Settings

Override these in `private/t4.env` and redeploy the unit. No image rebuild is needed.

| Setting | Default | Unit |
|---|---|---|
| `FEED_MAX_RECORDING_BYTES` / `FEED_RECOVER_RECORDING_BYTES` | 12 GiB / 11 GiB | feed |
| `FEED_MIN_FREE_BYTES` / `FEED_RECOVER_FREE_BYTES` | 8 GiB / 10 GiB | feed |
| `OPERATOR_TOPIC_RETENTION_MS` / `OPERATOR_TOPIC_RETENTION_BYTES` | 72 h / 1 GiB | feed (applied to the existing topic when the worker starts) |
| `RECOGNITION_OPENCV_THREADS` | 4 | operator |

The legacy multi-file commands (`compose.*.yaml` at the root with `.env` and `private/operator-rtsp.env`) still render the same services. They are removed in Phase 3. Do not mix them with the unit files on the same host after the switch.
