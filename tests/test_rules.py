from robot_telemetry_lint.model import (
    Config, LoggingConfig, MqttConfig, RosConfig, TelemetrySink,
)
from robot_telemetry_lint.rules import RULES, check_config


def _cfg(**kw):
    base = dict(path="t.yaml")
    base.update(kw)
    return Config(**base)


def test_clean_config_is_silent():
    cfg = _cfg(
        sinks=[TelemetrySink("camera", "https://approved.example.com/cam", "camera")],
        allowlist=["https://approved.example.com/cam"],
        mqtt=MqttConfig(broker="b", topic="robot/telemetry", use_tls=True, username="u"),
        ros=RosConfig(use_sros2=True, topics=["camera/image"]),
        logging=LoggingConfig(retention_days=30, has_policy=True),
    )
    assert check_config(cfg) == []


def test_rt1_no_allowlist():
    cfg = _cfg(sinks=[TelemetrySink("camera", "https://telemetry.example.com/upload", "camera")])
    issues = check_config(cfg)
    assert any(i.rule == "RT001" and "no allowlist" in i.message for i in issues)


def test_rt1_outside_allowlist():
    cfg = _cfg(
        sinks=[TelemetrySink("camera", "https://evil.example.com/cam", "camera")],
        allowlist=["https://approved.example.com/cam"],
    )
    issues = check_config(cfg)
    assert any(i.rule == "RT001" and "outside the allowlist" in i.message for i in issues)


def test_rt1_silent_when_allowed():
    cfg = _cfg(
        sinks=[TelemetrySink("camera", "https://approved.example.com/cam", "camera")],
        allowlist=["https://approved.example.com/cam"],
    )
    assert all(i.rule != "RT001" for i in check_config(cfg))


def test_rt2_mqtt_without_tls():
    cfg = _cfg(mqtt=MqttConfig(broker="b", topic="robot/telemetry", use_tls=False))
    assert any(i.rule == "RT002" for i in check_config(cfg))


def test_rt2_silent_with_tls_and_auth():
    cfg = _cfg(mqtt=MqttConfig(broker="b", topic="robot/telemetry", use_tls=True, username="u"))
    assert all(i.rule != "RT002" for i in check_config(cfg))


def test_rt3_ros_without_encryption():
    cfg = _cfg(ros=RosConfig(use_sros2=False, topics=["camera/image"]))
    assert any(i.rule == "RT003" for i in check_config(cfg))


def test_rt3_silent_with_sros2():
    cfg = _cfg(ros=RosConfig(use_sros2=True, topics=["camera/image"]))
    assert all(i.rule != "RT003" for i in check_config(cfg))


def test_rt4_unbounded_retention():
    cfg = _cfg(logging=LoggingConfig(retention_days=0))
    assert any(i.rule == "RT004" for i in check_config(cfg))


def test_rt5_no_policy():
    cfg = _cfg(logging=LoggingConfig(retention_days=30, has_policy=False))
    assert any(i.rule == "RT005" for i in check_config(cfg))


def test_rules_table_complete():
    ids = {r[0] for r in RULES}
    assert {"RT001", "RT002", "RT003", "RT004", "RT005"} == ids
