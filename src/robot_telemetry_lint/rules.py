"""Rules: RT001 sensitive telemetry egress, RT002 MQTT without TLS/auth,
RT003 ROS topics without encryption, RT004 unbounded retention, RT005 no
retention policy."""
from __future__ import annotations

from dataclasses import dataclass

from .model import Config


@dataclass
class Issue:
    rule: str
    severity: str
    message: str
    fix: str
    where: str = ""


def check_config(cfg: Config) -> list[Issue]:
    out: list[Issue] = []

    # RT001 — camera/GPS/log telemetry egress outside the allowlist
    for sink in cfg.sinks:
        if not cfg.allowlist:
            out.append(Issue(
                "RT001", "critical",
                f"{sink.kind} telemetry '{sink.name}' egresses to '{sink.url}' with no allowlist declared",
                "declare an allowlist of approved sinks and drop everything else",
                cfg.path,
            ))
        elif sink.url not in cfg.allowlist:
            out.append(Issue(
                "RT001", "critical",
                f"{sink.kind} telemetry '{sink.name}' egresses to '{sink.url}' outside the allowlist",
                "add the sink to the allowlist or remove the egress",
                cfg.path,
            ))

    # RT002 — MQTT topic published without TLS/auth
    if cfg.mqtt.topic and not cfg.mqtt.authenticated:
        out.append(Issue(
            "RT002", "high",
            f"MQTT topic '{cfg.mqtt.topic}' is published without TLS/auth",
            "enable use_tls and set broker credentials (or use SROS2)",
            cfg.path,
        ))

    # RT003 — ROS topics published without encryption
    if cfg.ros.topics and not cfg.ros.use_sros2:
        out.append(Issue(
            "RT003", "high",
            f"{len(cfg.ros.topics)} ROS topic(s) published without encryption (SROS2 off)",
            "enable SROS2 (use_sros2: true) or encrypt the topics",
            cfg.path,
        ))

    # RT004 — unbounded log retention
    if cfg.logging.retention_days == 0:
        out.append(Issue(
            "RT004", "medium",
            "log retention is unbounded (retention_days: 0)",
            "set retention_days to a finite value and add a purge job",
            cfg.path,
        ))

    # RT005 — no data-retention policy declared
    if not cfg.logging.has_policy:
        out.append(Issue(
            "RT005", "medium",
            "no data-retention policy is declared in the config",
            "declare a retention policy (retention_policy: true) and document it",
            cfg.path,
        ))

    return out


RULES = [
    ("RT001", "critical", "sensitive telemetry egresses outside the allowlist"),
    ("RT002", "high", "MQTT topic published without TLS/auth"),
    ("RT003", "high", "ROS topics published without encryption"),
    ("RT004", "medium", "log retention is unbounded"),
    ("RT005", "medium", "no data-retention policy declared"),
]
