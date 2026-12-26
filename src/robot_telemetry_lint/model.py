"""Config model: robot telemetry / logging configs, normalized from YAML/JSON
and ROS 2 launch XML."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    """Raised when a telemetry config cannot be parsed or is malformed."""


@dataclass
class TelemetrySink:
    name: str
    url: str
    kind: str = "telemetry"  # telemetry | log | camera | gps


@dataclass
class MqttConfig:
    broker: str = ""
    topic: str = ""
    use_tls: bool = False
    username: str = ""

    @property
    def authenticated(self) -> bool:
        return bool(self.use_tls and self.username)


@dataclass
class RosConfig:
    use_sros2: bool = False
    topics: list = field(default_factory=list)


@dataclass
class LoggingConfig:
    retention_days: int = 0
    has_policy: bool = False


@dataclass
class Config:
    path: str = ""
    sinks: list = field(default_factory=list)
    mqtt: MqttConfig = field(default_factory=MqttConfig)
    ros: RosConfig = field(default_factory=RosConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    allowlist: list = field(default_factory=list)
    raw: dict = field(default_factory=dict)


def _extract_mapping(data: dict) -> Config:
    cfg = Config()
    telemetry = data.get("telemetry", {}) or {}
    if isinstance(telemetry, dict):
        for name, spec in telemetry.items():
            if isinstance(spec, dict):
                url = str(spec.get("sink", ""))
                kind = str(spec.get("kind", "telemetry"))
                cfg.sinks.append(TelemetrySink(name=str(name), url=url, kind=kind))
            elif isinstance(spec, str):
                cfg.sinks.append(TelemetrySink(name=str(name), url=spec))
    mqtt_data = data.get("mqtt", {}) or {}
    if isinstance(mqtt_data, dict):
        cfg.mqtt = MqttConfig(
            broker=str(mqtt_data.get("broker", "")),
            topic=str(mqtt_data.get("topic", "")),
            use_tls=bool(mqtt_data.get("use_tls", False)),
            username=str(mqtt_data.get("username") or ""),
        )
    ros_data = data.get("ros", {}) or {}
    if isinstance(ros_data, dict):
        cfg.ros = RosConfig(
            use_sros2=bool(ros_data.get("use_sros2", False)),
            topics=list(ros_data.get("topics", []) or []),
        )
    log_data = data.get("logging", {}) or {}
    if isinstance(log_data, dict):
        cfg.logging = LoggingConfig(
            retention_days=int(log_data.get("retention_days", 0) or 0),
            has_policy=bool(log_data.get("retention_policy", False)),
        )
    cfg.allowlist = [str(u) for u in (data.get("allowlist") or [])]
    cfg.raw = data
    return cfg


def _extract_from_launch_xml(text: str) -> Config:
    """ROS 2 launch file: <param name="..." value="..."/> and remaps."""
    cfg = Config()
    for m in re.finditer(r'<param[^>]*name="([^"]+)"[^>]*value="([^"]*)"', text):
        name, value = m.group(1), m.group(2)
        if name in ("telemetry_sink", "log_sink", "camera_sink", "gps_sink"):
            cfg.sinks.append(TelemetrySink(name=name, url=value))
    for m in re.finditer(r'<remap from="([^"]+)" to="([^"]+)"', text):
        cfg.ros.topics.append(m.group(1))
    m = re.search(r'use_sros2="(\d+)"', text)
    if m:
        cfg.ros.use_sros2 = m.group(1) not in ("0", "false", "no")
    cfg.raw = {"_format": "ros2-launch-xml"}
    return cfg


def load(path: str | Path) -> Config:
    p = Path(path)
    if not p.exists():
        raise ConfigError(f"no such file: {p}")
    try:
        text = p.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ConfigError(f"unreadable: {exc}") from exc
    stripped = text.lstrip()
    if stripped.startswith("<"):
        cfg = _extract_from_launch_xml(text)
        cfg.path = str(p)
        return cfg
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        try:
            import yaml  # type: ignore

            data = yaml.safe_load(text)
        except ImportError as exc:
            raise ConfigError("file is neither XML nor YAML/JSON (PyYAML not installed)") from exc
        except Exception as exc:
            raise ConfigError(f"malformed YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError("config root must be a mapping")
    cfg = _extract_mapping(data)
    cfg.path = str(p)
    return cfg
