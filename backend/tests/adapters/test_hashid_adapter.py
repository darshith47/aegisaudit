from app.adapters.hashid_adapter import HashIdAdapter
from app.core.scope_engine import ScopeEngine


def test_hashid_build_command_returns_list():
    adapter = HashIdAdapter()
    cmd = adapter.build_command("5f4dcc3b5aa765d61d8327deb882cf99", {})
    assert isinstance(cmd, list)
    assert len(cmd) == 1
    assert all("shell" not in str(token).lower() for token in cmd)


def test_hashid_skips_scope_validation(monkeypatch, test_scope):
    adapter = HashIdAdapter()
    assert adapter.requires_network is False

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError(
            "ScopeEngine.validate_target must not be called for offline Hash-Identifier"
        )

    monkeypatch.setattr(ScopeEngine, "validate_target", fail_if_called)
    allowed, _ = adapter.validate_scope(test_scope, "5f4dcc3b5aa765d61d8327deb882cf99", {})
    assert allowed is True


def test_hashid_mock_and_parse():
    adapter = HashIdAdapter()
    output, findings = adapter.generate_mock_results("5f4dcc3b5aa765d61d8327deb882cf99", {})
    assert "[DEMO / MOCK]" in output
    assert len(findings) == 1
    parsed = adapter.parse_output(output)
    assert len(parsed) == 1
    assert "MD5" in parsed[0]["details"]
