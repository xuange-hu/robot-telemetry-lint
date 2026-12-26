from robot_telemetry_lint.model import Config, ConfigError, load


def test_load_yaml(tmp_path):
    p = tmp_path / "t.yaml"
    p.write_text(
        "telemetry:\n"
        "  camera:\n"
        "    sink: https://telemetry.example.com/upload\n"
        "    kind: camera\n"
        "mqtt:\n"
        "  broker: mqtt.example.com\n"
        "  topic: robot/+/telemetry\n"
        "  use_tls: false\n"
        "logging:\n"
        "  retention_days: 0\n",
        encoding="utf-8",
    )
    cfg = load(p)
    assert isinstance(cfg, Config)
    assert cfg.sinks[0].name == "camera"
    assert cfg.sinks[0].kind == "camera"
    assert cfg.mqtt.topic == "robot/+/telemetry"
    assert cfg.mqtt.use_tls is False
    assert cfg.logging.retention_days == 0


def test_load_json(tmp_path):
    import json

    p = tmp_path / "t.json"
    p.write_text(json.dumps({
        "telemetry": {"gps": {"sink": "https://x.example.com/gps", "kind": "gps"}},
        "allowlist": ["https://x.example.com/gps"],
    }), encoding="utf-8")
    cfg = load(p)
    assert cfg.sinks[0].kind == "gps"
    assert cfg.allowlist == ["https://x.example.com/gps"]


def test_load_ros_launch_xml(tmp_path):
    p = tmp_path / "launch.xml"
    p.write_text(
        '<launch>\n'
        '  <param name="telemetry_sink" value="https://telemetry.example.com/upload"/>\n'
        '  <remap from="camera/image" to="robot/camera"/>\n'
        '  <param name="use_sros2" value="0"/>\n'
        '</launch>\n',
        encoding="utf-8",
    )
    cfg = load(p)
    assert cfg.sinks[0].name == "telemetry_sink"
    assert "camera/image" in cfg.ros.topics
    assert cfg.ros.use_sros2 is False


def test_missing_file(tmp_path):
    import pytest

    with pytest.raises(ConfigError):
        load(tmp_path / "gone.yaml")


def test_malformed_root(tmp_path):
    import json

    p = tmp_path / "bad.json"
    p.write_text("[]", encoding="utf-8")
    import pytest

    with pytest.raises(ConfigError):
        load(p)
