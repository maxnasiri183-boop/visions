# Operator throughput

Open **Operator feed and search** in Grafana. The first two charts show aggregate and per-source series. The host binds the dashboard to localhost. [Operator dashboard](http://127.0.0.1:13000/d/visions-operator/operator-feed-and-search)

| Measurement | Counting boundary and time basis |
|---|---|
| Observed input FPS | Java emits a frame receipt after FFmpeg decodes a frame and before the detector processes it. Count receipts over five wall-clock seconds. A retry read adds a receipt. The input is a recorded two-second RTSP segment. |
| Processed FPS | Count first durable frame commits over five wall-clock seconds, including zero-face frames. The unique key is occurrence and frame index. A checkpoint replay keeps the original frame. |
| Target FPS | Current occurrence frame count divided by source duration in seconds, multiplied by the occurrence's speed (1 for camera recordings). The current occurrence takes precedence over queued work. |
| Published observations/s | Independent Kafka consumer counts messages on the operator topic including replay of an existing detection ID. Graph the rate of the per-source counter over one minute. Several observations may originate in one frame. |
| First SQL-visible observations/s | The existing SQL observer polls StarRocks every 250 ms. The first observed row for a detection ID increments its source counter in the same SQLite transaction that saves its first visibility time. Graph the counter rate over one minute. |
| New observations in selected time range | Grafana subtracts each source's first observed cumulative counter from the last observation inside the selected range and sums for the aggregate. It uses the minimum for the first value of a monotonic counter, requires two samples and suppresses intervals that span a counter reset. The result counts whole observations between measured scrape boundaries. The acceptance test reconciles those same integer deltas. [Prometheus query functions](https://prometheus.io/docs/prometheus/latest/querying/functions/) |
| Ingestion to SQL visibility p95 | The interval begins at the detector's UTC frame receipt and ends at the first successful SQL poll. A trailing five-minute window supplies the nearest-rank p95. The all-source value pools the observed intervals. Each source also exports its sample count. |
| Completed missing frames and lag | Completed missing frames compare source frame count to contiguous durable frame checkpoints on completed occurrences. Queue delay uses scheduled wall time. Routine Load lag uses the broker offsets reported by StarRocks. A late frame can still reach its checkpoint. |
| Gallery identities and SQL observations | The published gallery size counts distinct people with a reference in the active gallery version. A separate sampler queries at most once per five minutes. Its retained SQL row count comes directly from the StarRocks primary-key table across all operator runs. Cumulative first-visible observations for the active run continue across retention. A single person can produce many observations. |

After a reader interruption, newly consumed broker records can appear as a short catch-up burst in the publication rate. The observer offset-lag panel shows how much remains to read.

The exporter samples SQLite, its Kafka observer and SQL approximately every four seconds. Prometheus scrapes it every five seconds. Graph gaps indicate missing measurements. **Measurement availability** distinguishes a failed exporter scrape, missing telemetry, an unavailable downstream observer and observed zero traffic. A failed SQL count suppresses the retained-row gauge. A successful sample older than ten minutes also becomes stale. The availability status and sample age in seconds explain gaps. Current gallery versions expose their materialized distinct-person count. Legacy galleries use the five-minute sampler. Source names and partition numbers bound metric cardinality. Detection IDs remain in the private evidence report.

The Kafka observer begins at the then-current end offset on first installation. SQLite stores per-partition next offsets and per-source publication totals atomically. Restart resumes at the stored offset. Messages belonging to another fixture database or an invalid payload increment an unmapped-record diagnostic. If retention has already removed unseen offsets, the reader records how many offsets it missed and resumes at the first available one. The first-SQL-visible table backfills from retained observations plus expiry summaries and updates only on the first visibility transition. Deleting an old clip leaves its cumulative count intact. These two counters therefore have different historical start points.

## Checks

Run `make test-feed` (it includes `apps/feed/tests/check_throughput_ledger.py`) for a disposable SQLite check of rollback, pre-migration counts, restart, retried offset delivery and retention gaps.

The pipeline alert rules (`infra/monitoring/grafana/provisioning/alerting/rules.yaml`) watch the same series: Routine Load state and lag, observations awaiting SQL, camera heartbeats and the exporter's pipeline health. The two-speed file-feed measurement from the A100 pilot (2026-11-24) is in Git history; speed control was removed with the planner.
