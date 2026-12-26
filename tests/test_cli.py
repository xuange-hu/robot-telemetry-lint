from robot_telemetry_lint.cli import main


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


VULN = (
    "telemetry:\n"
    "  camera:\n"
    "    sink: https://telemetry.example.com/upload\n"
    "    kind: camera\n"
    "mqtt:\n"
    "  broker: mqtt.example.com\n"
    "  topic: robot/+/telemetry\n"
    "  use_tls: false\n"
    "logging:\n"
    "  retention_days: 0\n"
)


def test_scan_reports_and_exit_code(tmp_path, capsys):
    p = _write(tmp_path, "t.yaml", VULN)
    assert main(["scan", str(p)]) == 1
    out = capsys.readouterr().out
    assert "RT001" in out and "RT002" in out and "RT004" in out


def test_scan_clean_exit_zero(tmp_path, capsys):
    p = _write(tmp_path, "t.yaml", (
        "telemetry:\n"
        "  camera:\n"
        "    sink: https://approved.example.com/cam\n"
        "    kind: camera\n"
        "allowlist:\n"
        "  - https://approved.example.com/cam\n"
        "mqtt:\n"
        "  broker: b\n"
        "  topic: robot/telemetry\n"
        "  use_tls: true\n"
        "  username: u\n"
        "ros:\n"
        "  use_sros2: true\n"
        "  topics: [camera/image]\n"
        "logging:\n"
        "  retention_days: 30\n"
        "  retention_policy: true\n"
    ))
    assert main(["scan", str(p)]) == 0
    assert "no findings" in capsys.readouterr().out


def test_missing_path_exit_two(tmp_path, capsys):
    assert main(["scan", str(tmp_path / "gone.yaml")]) == 2
    assert "no such file" in capsys.readouterr().err


def test_rules_subcommand(tmp_path, capsys):
    assert main(["rules"]) == 0
    out = capsys.readouterr().out
    assert "RT001" in out and "RT005" in out


def test_no_command_is_usage_error(capsys):
    import pytest

    with pytest.raises(SystemExit):
        main([])


def test_output_file(tmp_path):
    p = _write(tmp_path, "t.yaml", VULN)
    out = tmp_path / "report.txt"
    assert main(["scan", str(p), "-o", str(out)]) == 1
    assert "RT001" in out.read_text(encoding="utf-8")
