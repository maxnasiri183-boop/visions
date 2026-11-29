"""Operator topic retention comes from configuration and reaches an existing topic."""

import os
from unittest.mock import MagicMock, patch

from kafka.admin import ConfigResourceType
from kafka.errors import TopicAlreadyExistsError

from visions_feed import backend


def provision_with(admin):
    with (
        patch.object(backend, "store", return_value=MagicMock()),
        patch.object(backend, "KafkaAdminClient", return_value=admin),
        patch.object(backend, "sql", side_effect=RuntimeError("stop after Kafka")),
    ):
        try:
            backend.provision()
        except RuntimeError as error:
            assert str(error) == "stop after Kafka"


os.environ.pop("OPERATOR_TOPIC_RETENTION_MS", None)
os.environ.pop("OPERATOR_TOPIC_RETENTION_BYTES", None)
assert backend.topic_configs() == {
    "retention.ms": str(72 * 3600 * 1000),
    "segment.ms": "300000",
    "retention.bytes": str(1024**3),
}

fresh = MagicMock()
provision_with(fresh)
topic = fresh.create_topics.call_args.args[0][0]
assert topic.name == backend.TOPIC and topic.topic_configs["retention.ms"] == "259200000"
fresh.alter_configs.assert_not_called()

os.environ.update(OPERATOR_TOPIC_RETENTION_MS="86400000", OPERATOR_TOPIC_RETENTION_BYTES="536870912")
existing = MagicMock()
existing.create_topics.side_effect = TopicAlreadyExistsError()
provision_with(existing)
(resource,) = existing.alter_configs.call_args.args[0]
assert resource.resource_type == ConfigResourceType.TOPIC and resource.name == backend.TOPIC
assert resource.configs == {"retention.ms": "86400000", "segment.ms": "300000", "retention.bytes": "536870912"}

os.environ["OPERATOR_TOPIC_RETENTION_MS"] = "1000"
try:
    backend.topic_configs()
except ValueError:
    pass
else:
    raise AssertionError("A retention below one hour must be rejected")
print("PASS operator topic retention: defaults, existing topic update, lower bound")
