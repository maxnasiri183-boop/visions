# Refactoring plan

Approved 2026-11-28. Each phase is a local branch, independently testable and reversible. Each phase starts and ends with the `AGENTS.md` fixed-clip baseline (detection, Kafka replay, SQL, recognition) and deploys by commit SHA.

## Decisions

| Topic | Decision |
|---|---|
| Target | One T4 host with RTSP cameras. The A100 paths and the file-feed planner are removed after their dependencies are migrated. |
| Hardware | The detector and its CUDA runtime sit behind one concrete boundary: the detector process protocol and its image. Nothing else knows about the GPU. No abstraction for hardware that is not deployed. |
| Review UI | Kept as a separate engineering tool. |
| Operations dashboard | Its useful panels move to Grafana, fed by the existing `container-monitor` collector. Then `web/operations.py` is removed. |
| Deployment | Docker Compose. The existing project, volume and network names are kept. |
| Versions | `infra/t4/versions.env` is tracked in Git and names every image by SHA, third-party images included. Secrets stay in `private/`. |
| Build, test, deploy | Root `Makefile` with `test`, `build`, `release`, `deploy` and `rollback`, both for the whole system and for each component, run in pinned containers. No external CI yet; a future CI runs the same targets. |
| Data ownership | Each SQLite database has one owner. The owner publishes a typed read module and an event table. Other modules call these in-process and never use the owner's tables. |
| Packaging | The unmerged `packaging/*` stack is rebased onto the current code as Phase 1. |
| Research | The evaluation moves to the RTSP simulator. Research code stays out of the runtime images. |
| Principles | No circular dependencies between feed, identity and operator. Persisted JSON, events and schemas stay backward compatible. Prefer deep modules to small functions. Preserve data. Avoid overengineering. |

## Phases

| # | Phase | Acceptance criteria |
|---|---|---|
| 0 | Isolate the recording cap (12 GiB, cleanup down to 11 GiB; emergency cleanup below 8 GiB free, stopping at 10 GiB). Record a baseline under `private/`. Expire recordings in batches so cleanup outpaces three cameras (about 11 occurrences/s instead of 0.5/s). Recover the SQL rows missing from the Routine Load incident. | Cap deployed; cameras recording; SQL consistent; baseline before and after equal |
| 1 | Land `packaging/*` (`apps/`, `libs/`, `infra/`, `research/`, `tools/`) on top of the current code, keeping the latest operator UI commits. | The stack's Compose-model and build-context checks pass; the frontend bundle matches; VM deploy and revision check pass; baseline equal |
| 2 | Reproducible build, test and deploy: Makefile, bake file, per-image `test` stages, `versions.env`, one Compose file per unit. Kafka retention becomes deployment configuration (see Reliability). Host runbook. | A clean clone builds, tests and deploys with only Docker; `make deploy-<c>` changes only that component; rollback rehearsed; volume and network names identical |
| 3 | Remove legacy code: planner, A100 worker, CPU detector, compatibility symlinks, file-feed tools, `replay_controls`. Migrate Operations to Grafana, then remove it. Add pipeline alerts (see Reliability). | No remaining references; every Grafana panel has data; alerts fire in a rehearsal; baseline equal |
| 4 | Explicit contracts: detector protocol with Java↔Python golden-file tests and one parser, a single source for topic and bucket names, typed settings, one schema owner per database. Add the Routine Load resume guard and the SQL recovery tool (see Reliability). | One protocol parser; golden test passes; resume guard refuses a gap in a test; baseline equal |
| 5 | Data ownership: `visions_feed.published` and `identity.published`, an occurrence event table, recognition storing its cursors in its own database, the operator merging the two in Python, and a rule check. | Rule check passes; regression test for recognition working on `expiring` occurrences; `/frames` p95 latency within 10% |
| 6 | Simplify oversized functions: `expire`, `exporter.snapshot`, `operator/server.py`, the frontend data hooks. | `/metrics` output identical side by side; retention checks pass |

## Progress

| Phase | State |
|---|---|
| 0 | Done 2026-11-29. Cap, batched expiry and SQL recovery deployed and verified. |
| 1 | Done 2026-11-29. Packaging stack deployed (0b36cf2); fixed clip, replay and bundle identical. |
| 2 | Done 2026-11-29. `Makefile`, `infra/units/`, `infra/t4/versions.env`, Kafka retention 72 h / 1 GiB, [deploy guide](deploy.md) and [runbook](runbook-t4.md). Live host switched to the unit files; feed deployed alone and rollback rehearsed. Deviations: no bake file (the Makefile declares the build order); the operator frontend builds on the host because no Node image is reachable from it; the legacy root Compose files stay until Phase 3. |

## Reliability: a failure in the data pipeline must not stay undetected

Context: on 2026-11-28 StarRocks paused Routine Load because the host disk was full, and no alert fired. Kafka's 2 h retention then removed offsets the job had not consumed. Resuming it without checking offsets skipped rows that were still in Kafka. 266 rows were recovered afterwards from `feed.sqlite` (procedure below).

| Item | Phase | Behaviour |
|---|---|---|
| Resume guard | 4 | One command resumes Routine Load. It compares the job's committed offset with Kafka's earliest and latest offsets. If the next offset is older than Kafka's earliest, it refuses, reports the missing range and points to the recovery tool. A job is never resumed from `OFFSET_END` silently. |
| Alerts | 3 | Grafana alerts when Routine Load is not `RUNNING` for 5 minutes, when Kafka→SQL lag or `pending_sql` keeps growing for 10 minutes, and when free disk falls below the emergency threshold. The feed health check reports unhealthy in the same conditions, so it shows in `docker ps`. |
| Kafka retention | 2 (done) | `retention.ms` and `retention.bytes` for `face.operator.v1` become deployment settings in `versions.env` (today they are hard-coded to 2 h and 256 MiB in `feed/backend.py`). Defaults sized for a 24 h outage at the current rate, within the disk budget. |
| Recovery tool | 4 | Repeatable and idempotent: find observations with `sql_visible_at IS NULL` older than the lag threshold, export a backup, compare with Kafka where retained, load with one labelled strict Stream Load, verify every column, and let the SQL observer mark them visible. |
| Recorder heartbeat | 3 | The recorder writes its source heartbeat only when it has caught up with ffmpeg, so a registration backlog under SQLite contention shows a recording camera as offline. Heartbeat on a timer from the camera loop, and report the registration backlog as a metric. |
| Recorder restart | 3 | On restart the recorder registers the previous session's unregistered segments before it starts capturing that camera, so a deploy loses about 2 minutes of footage per camera. Start capture first and recover the old session in the background. |
| Host runbook | 2 (done, [runbook-t4.md](runbook-t4.md)) | Docker on this host is a snap. After a snap refresh, AppArmor can deny container signals, and a daemon restart can leave stale runtime state (`container with given ID already exists`). Covers checks, the `snap restart docker` recovery, starting Visions in dependency order, and `docker pause` as a safe way to stop the recorder. |

### Manual SQL recovery procedure (until the tool exists)

1. Find the missing set: in `feed.sqlite`, rows in `observations` with `sql_visible_at IS NULL` whose Kafka offset is below the Routine Load progress. Confirm the IDs are absent from `visions_operator.face_detections`.
2. Back up those rows (event JSON and offsets) under `private/`.
3. For offsets still in Kafka, check that the key and payload equal `event_json`.
4. Load the `event_json` payloads with one Stream Load labelled after the offset range, with `strict_mode=true` and `max_filter_ratio=0`. Rerunning with the same label is rejected, so the load is idempotent.
5. Check the row count, distinct IDs and all columns against the backup.
6. Confirm the feed SQL observer marks the rows visible and `pending_sql` returns to normal.
