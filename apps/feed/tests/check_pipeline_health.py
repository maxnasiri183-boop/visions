"""Pipeline health: lasting Kafka-to-SQL problems fail the exporter health check."""

import os
import tempfile

os.environ["OPERATOR_DATA"] = tempfile.mkdtemp()
from visions_feed import exporter  # noqa: E402

healthy = {"routine_load": {"state": "RUNNING", "lag": 3}, "pending_sql": 4}
paused = {"routine_load": {"state": "PAUSED", "lag": 40, "last_error": "disk exceed limit"}, "pending_sql": 900}

assert exporter.pipeline_problems(healthy, 0) == []
# A problem is reported only once it outlasts the grace period ...
assert exporter.pipeline_problems(paused, 100) == []
problems = exporter.pipeline_problems(paused, 100 + exporter.PIPELINE_GRACE)
assert len(problems) == 2 and "PAUSED" in problems[0] and "900" in problems[1], problems
# ... and clears, with a fresh grace period, when the condition recovers.
assert exporter.pipeline_problems(healthy, 1000) == []
assert exporter.pipeline_problems(paused, 1001) == []
unavailable = {"routine_load": {"state": "unavailable", "last_error": "OperationalError"}, "pending_sql": 0}
assert exporter.pipeline_problems(unavailable, 1001 + exporter.PIPELINE_GRACE) == ["Routine Load unavailable: OperationalError"]
metrics = exporter.scrape({"pipeline_problems": ["x"]}).decode()
assert "visions_operator_pipeline_healthy 0.0" in metrics
print("PASS pipeline health: grace period, recovery, unavailable StarRocks, metric")
