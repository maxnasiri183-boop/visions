# Visions packaging

## What runs

The RTSP recorder creates an occurrence for each two-second segment of a camera. The feed worker hands the segment to the Java detector. The detector decodes frames, runs YuNet on the T4, stores crops and manifests in S3, and publishes keyed detection events to Kafka. StarRocks Routine Load ingests the events. The feed persists occurrence and frame information in SQLite. Recognition reads those observations and video frames, compares faces against the versioned gallery, and saves its decisions. The operator API joins that evidence to the retained media and serves the built browser client. Engineering Review has its own fixture, event trace and replay API.

| Runnable | Source and build | Deployment unit |
|---|---|---|
| Java detector | `apps/detection-worker`, `libs/contracts`, `libs/vision-onnx`. JDK 21, Gradle 8.14.3, FFmpeg, ONNX Runtime GPU. `make build-detector`, `make test-detector`. | Base of the feed image; `detector-gpu` on-demand job in `review` |
| RTSP recorder, detection worker, retention | `apps/feed/src/visions_feed/{rtsp,worker,backend,retention}.py`. `make build-feed`, `make test-feed`. | `feed` |
| Feed metrics, pipeline health, soak observer | `apps/feed/src/visions_feed/{exporter,soak,health}.py`, same image. | `feed` |
| Camera publishers | `apps/feed-simulator/publish.sh` in the FFmpeg image; MediaMTX upstream. | `simulator`, `camera4` |
| Operator API and browser | `apps/operator/frontend` (React, TypeScript, Vite) builds into `apps/operator/src/visions_operator/dist` (Flask, Waitress). `make build-operator`, `make test-operator`. | `operator` |
| Recognition, gallery setup, appearance CLI | `apps/operator/src/identity/{worker,setup,sightings}.py`, same image. | `operator` |
| Engineering Review | `apps/review/src/visions_review`. `make build-review`. | `review` |
| Kafka, MinIO, StarRocks | Upstream images pinned in `infra/t4/versions.env`; StarRocks DDL in `infra/starrocks/`. | `backend` |
| Prometheus, Grafana, collectors, host metrics | `infra/monitoring/` (dashboards, alert rules, `container_health.py`, `host_metrics.py`). | `monitoring` |
| Identity research | `research/identity/src/identity`. `python -m pip install ./apps/operator ./research/identity`, or the operator image's `research` target. Not in the runtime images. | — |
| Photo examples, notebook | `research/portraits`, `research/notebooks`. `python -m research.portraits.samples`, `python -m research.portraits.vision`. | — |

Build, test and deployment commands are in the [deployment guide](deploy.md). Each image is tagged with the commit it was built from and labelled with `org.opencontainers.image.revision`.

## Engineering commands

| Purpose | Commands |
|---|---|
| Engineering fixture and Java event stream | `tools/fixture.py` prepares the pinned clip and model. `tools/acceptance.py`, `tools/characterize_worker.py` and `tools/check_frame_events.py` run the on-demand GPU detector through S3, Kafka and StarRocks. `tools/browser_check.py` drives Review with Playwright. |
| Feed regression | `apps/feed/tests/check_*.py` (run by `make test-feed` on disposable stores). |
| Operator evidence | `tools/check_identity_first.py` uses a temporary fixture (`make test-operator`). `apps/operator/tests/check_retained_frames.py` and `tools/check_operator_decoder.py` read retained media. `tools/check_gallery_replay.py`, `tools/check_operator_browser.py`, `tools/check_identified_browser.py` and `apps/operator/tests/check_video_workspace.py` drive the operator UI with Playwright. `tools/pin_review_example.py` preserves a chosen private example. |
| Gallery scale | `tools/gallery_scale.py` generates synthetic galleries; `apps/operator/tests/gallery-scale.compose.yaml` serves one on loopback port 8094. See the [scale guide](gallery-scale.md). |
| Diagrams | `tools/render_diagram.py` turns draw.io XML into an editable `docs/diagrams/*.drawio.svg` and an optional PNG preview, using the pinned draw.io viewer and Playwright. |
| Deployment | `tools/check_units.py` compares the host with the unit files; `tools/check_deployed_revision.sh` checks served revisions and assets; `tools/check_build_contexts.py` checks each Docker build context's exact file set. |

## Layout

```text
apps/
  detection-worker/         Java application, tests and the CUDA Dockerfile (with a test stage)
  feed/                     Python distribution, Dockerfile and tests
  feed-simulator/           FFmpeg RTSP publisher script
  operator/                 frontend/, src/{visions_operator,identity}/, tests/
  review/                   engineering API, evidence clients and static browser
libs/{contracts,vision-onnx}/  Gradle libraries
infra/
  units/                    one Compose file per deployment unit
  t4/versions.env           pinned images (tracked)
  starrocks/                detection table and Routine Load DDL
  monitoring/               Prometheus, Grafana dashboards and alert rules, collectors
research/{identity,portraits,notebooks}/
tools/                      cross-application checks and engineering harnesses
docs/                       operator, engineering and deployment runbooks
Makefile                    build, test, release, deploy, check, rollback
```

The Dockerfiles use the repository root as build context with per-Dockerfile allowlists (`*.dockerignore`), so private data and sibling applications never enter an image. Host launches set `OPERATOR_DATA` (feed), `OPERATOR_ROOT` (identity) and `PRIVATE` (Review) to prepared absolute directories, and `VISIONS_DETECTIONS_SQL` to the DDL under `infra/starrocks/`. [Docker build contexts](https://docs.docker.com/build/concepts/context/) · [Gradle multi-project builds](https://docs.gradle.org/current/userguide/multi_project_builds.html) · [PyPA source layouts](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/)

The move from the earlier flat layout and its verification are recorded in Git history (commits up to `8be2ff3`).
