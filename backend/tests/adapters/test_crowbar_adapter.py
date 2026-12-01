from app.adapters.crowbar_adapter import CrowbarAdapter


def test_crowbar_build_command_returns_list():
    adapter = CrowbarAdapter()
    cmd = adapter.build_command("10.0.0.15", {"username": "admin", "service": "rdp", "port": 3389})
    assert isinstance(cmd, list)
    assert all("shell" not in str(token).lower() for token in cmd)
    assert "-b" in cmd
    assert "rdp" in cmd
    assert "-s" in cmd
    assert "10.0.0.15" in cmd
    assert "-p" in cmd
    assert "3389" in cmd
    assert "-c" in cmd
    assert "4" in cmd


def test_crowbar_scope_validation(test_scope):
    adapter = CrowbarAdapter()
    assert adapter.requires_network is True

    rejected, reason = adapter.validate_scope(
        test_scope, "8.8.8.8", {"port": 3389, "service": "rdp"}
    )
    assert rejected is False
    assert "OUT-OF-SCOPE" in reason

    allowed, _ = adapter.validate_scope(test_scope, "10.0.0.15", {"port": 3389, "service": "rdp"})
    assert allowed is True


def test_crowbar_mock_and_parse():
    adapter = CrowbarAdapter()
    output, findings = adapter.generate_mock_results("10.0.0.15", {"service": "rdp", "port": 3389})
    assert "[DEMO / MOCK]" in output
    assert len(findings) == 1
    assert findings[0]["severity"] == "CRITICAL"
    parsed = adapter.parse_output(output)
    assert len(parsed) == 1
