# robot-telemetry-lint

Audit **robot and ROS telemetry / logging configs** for the privacy issues that
matter once a robot ships: camera frames and GPS traces flowing to an
untrusted cloud endpoint, MQTT topics published without TLS or auth, ROS
topics without encryption, and logs retained forever with no retention policy.

Robots are IoT devices with legs. Their telemetry is personal data —
`robot-telemetry-lint` is the design-time lint for it.

## Install

```bash
pip install robot-telemetry-lint
```

## Quick start (中文)

```bash
# 审计一个遥测/日志配置（YAML/JSON/ROS launch XML）
robot-telemetry-lint scan telemetry.yaml

# 敏感数据外发时门禁失败
robot-telemetry-lint scan configs/ --fail-on high

# 列出规则
robot-telemetry-lint rules
```

退出码：0 干净 · 1 有发现 · 2 用法/解析错误。

## Usage (English)

```bash
# audit one telemetry/log config
robot-telemetry-lint scan telemetry.yaml

# fail the gate on high findings
robot-telemetry-lint scan configs/ --fail-on high

# list the rule set
robot-telemetry-lint rules
```

Exit codes: 0 clean · 1 findings · 2 usage/parse error.

## Config formats

```yaml
# telemetry.yaml
telemetry:
  camera:
    sink: https://telemetry.example.com/upload   # RT001: no allowlist
    enabled: true
  gps:
    sink: https://telemetry.example.com/gps
mqtt:
  broker: mqtt.example.com
  topic: robot/+/telemetry
  use_tls: false                                # RT002
  username: null                                # RT002
logging:
  retention_days: 0                            # RT004: infinite retention
```

## Rules

| ID | Severity | What it catches |
|----|----------|-----------------|
| RT001 | critical | Camera/GPS/log telemetry egress to an endpoint outside the allowlist (sensitive data leaves the robot) |
| RT002 | high | MQTT topic published without TLS or auth (cleartext telemetry on the wire) |
| RT003 | high | ROS topic published without encryption (SROS2 off / no key) |
| RT004 | medium | Telemetry/log retention is unbounded (PII kept forever) |
| RT005 | medium | No data-retention policy declared in the config |

## Example

```text
$ robot-telemetry-lint scan telemetry.yaml
RT001  critical  camera telemetry 'camera' egresses to 'https://telemetry.example.com/upload' with no allowlist declared
        fix: declare an allowlist of approved sinks and drop everything else
RT001  critical  gps telemetry 'gps' egresses to 'https://telemetry.example.com/gps' with no allowlist declared
        fix: declare an allowlist of approved sinks and drop everything else
RT002  high     MQTT topic 'robot/+/telemetry' is published without TLS/auth
        fix: enable use_tls and set broker credentials (or use SROS2)
RT004  medium   log retention is unbounded (retention_days: 0)
        fix: set retention_days to a finite value and add a purge job
RT005  medium   no data-retention policy is declared in the config
        fix: declare a retention policy (retention_policy: true) and document it
5 findings (2 medium, 1 high, 2 critical)  max high
```

## Test

```bash
python -m pytest -q
```

## Known limits

- Audits the *config*, not the runtime: it cannot see what a node publishes at
  execution time.
- ROS launch XML parsing covers the common `node`/`param`/`remap` patterns;
  exotic custom plugins may need a mapping file (planned).
