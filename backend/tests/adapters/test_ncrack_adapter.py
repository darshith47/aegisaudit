from app.adapters.ncrack_adapter import NcrackAdapter


def test_ncrack_build_command_returns_list():
    adapter = NcrackAdapter()
    cmd = adapter.build_command("10.0.0.15", {"username": "admin", "service": "ssh", "port": 22})
    assert isinstance(cmd, list)
    assert all("shell" not in str(token).lower() for token in cmd)
    assert "ssh://10.0.0.15:22" in cmd
    assert "-M" not in cmd
    assert "-U" in cmd
    assert "--connection-limit" in cmd
    assert "4" in cmd
    assert "-f" in cmd


def test_ncrack_scope_validation(test_scope):
    adapter = NcrackAdapter()
    assert adapter.requires_network is True

    rejected, reason = adapter.validate_scope(test_scope, "8.8.8.8", {"port": 22, "service": "ssh"})
    assert rejected is False
    assert "OUT-OF-SCOPE" in reason

    allowed, _ = adapter.validate_scope(test_scope, "10.0.0.15", {"port": 22, "service": "ssh"})
    assert allowed is True


def test_ncrack_mock_and_parse():
    adapter = NcrackAdapter()
    output, findings = adapter.generate_mock_results("10.0.0.15", {"service": "ssh", "port": 22})
    assert "[DEMO / MOCK]" in output
    assert len(findings) == 1
    assert findings[0]["severity"] == "CRITICAL"
    parsed = adapter.parse_output(output)
    assert len(parsed) == 1
