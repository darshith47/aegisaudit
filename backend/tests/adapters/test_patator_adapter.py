import sys

from app.adapters.patator_adapter import PatatorAdapter


def test_patator_build_command_returns_list():
    adapter = PatatorAdapter()
    cmd = adapter.build_command("10.0.0.15", {"username": "admin", "service": "ssh", "port": 22})
    assert isinstance(cmd, list)
    assert all("shell" not in str(token).lower() for token in cmd)
    assert cmd[0] == sys.executable
    assert cmd[1:4] == ["-m", "patator", "ssh_login"]
    assert "host=10.0.0.15" in cmd
    assert "port=22" in cmd
    assert "password=FILE0" in cmd
    assert "--threads=4" in cmd


def test_patator_scope_validation(test_scope):
    adapter = PatatorAdapter()
    assert adapter.requires_network is True

    rejected, reason = adapter.validate_scope(test_scope, "8.8.8.8", {"port": 22, "service": "ssh"})
    assert rejected is False
    assert "OUT-OF-SCOPE" in reason

    allowed, _ = adapter.validate_scope(test_scope, "10.0.0.15", {"port": 22, "service": "ssh"})
    assert allowed is True


def test_patator_mock_and_parse():
    adapter = PatatorAdapter()
    output, findings = adapter.generate_mock_results("10.0.0.15", {"service": "ssh", "port": 22})
    assert "[DEMO / MOCK]" in output
    assert len(findings) == 1
    assert findings[0]["severity"] == "CRITICAL"
    parsed = adapter.parse_output(output)
    assert len(parsed) == 1
