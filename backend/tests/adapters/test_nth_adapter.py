from app.adapters.nth_adapter import NthAdapter
from app.core.scope_engine import ScopeEngine


def test_nth_build_command_returns_list():
    adapter = NthAdapter()
    cmd = adapter.build_command("5f4dcc3b5aa765d61d8327deb882cf99", {})
    assert isinstance(cmd, list)
    assert all("shell" not in str(token).lower() for token in cmd)
    assert "-t" in cmd
    assert "5f4dcc3b5aa765d61d8327deb882cf99" in cmd


def test_nth_skips_scope_validation(monkeypatch, test_scope):
    adapter = NthAdapter()
    assert adapter.requires_network is False

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("ScopeEngine.validate_target must not be called for offline NTH")

    monkeypatch.setattr(ScopeEngine, "validate_target", fail_if_called)
    allowed, _ = adapter.validate_scope(test_scope, "5f4dcc3b5aa765d61d8327deb882cf99", {})
    assert allowed is True


def test_nth_mock_and_parse():
    adapter = NthAdapter()
    output, findings = adapter.generate_mock_results("5f4dcc3b5aa765d61d8327deb882cf99", {})
    assert "[DEMO / MOCK]" in output
    assert len(findings) == 1
    parsed = adapter.parse_output('{"5f4dcc3b5aa765d61d8327deb882cf99": [{"name": "MD5"}]}')
    assert len(parsed) == 1
    assert "MD5" in parsed[0]["details"]
