from pathlib import Path

from app.adapters.cewl_adapter import CewlAdapter
from app.core.scope_engine import ScopeEngine


def test_cewl_build_command_returns_list(monkeypatch, tmp_path):
    monkeypatch.setattr("app.adapters.cewl_adapter.settings.WORDLIST_ARTIFACT_DIR", str(tmp_path))
    adapter = CewlAdapter()
    cmd = adapter.build_command("http://demo.lab", {"output_filename": "demo_words.txt"})
    assert isinstance(cmd, list)
    assert all("shell" not in str(token).lower() for token in cmd)
    assert "-d" in cmd
    assert "-m" in cmd
    assert "-w" in cmd
    assert str(Path(tmp_path) / "demo_words.txt") in cmd
    assert "http://demo.lab" in cmd


def test_cewl_skips_scope_validation(monkeypatch, test_scope):
    adapter = CewlAdapter()
    assert adapter.requires_network is False

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("ScopeEngine.validate_target must not be called for offline CeWL")

    monkeypatch.setattr(ScopeEngine, "validate_target", fail_if_called)
    allowed, _ = adapter.validate_scope(test_scope, "http://demo.lab", {})
    assert allowed is True


def test_cewl_mock_and_parse(monkeypatch, tmp_path):
    monkeypatch.setattr("app.adapters.cewl_adapter.settings.WORDLIST_ARTIFACT_DIR", str(tmp_path))
    adapter = CewlAdapter()
    output, findings = adapter.generate_mock_results("http://demo.lab", {})
    assert "[DEMO / MOCK]" in output
    assert str(tmp_path) in output
    assert len(findings) == 1
    assert len(adapter.parse_output(output)) == 1
