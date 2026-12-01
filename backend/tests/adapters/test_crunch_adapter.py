from pathlib import Path

import pytest

from app.adapters.crunch_adapter import CrunchAdapter
from app.core.scope_engine import ScopeEngine


def test_crunch_build_command_returns_list(monkeypatch, tmp_path):
    monkeypatch.setattr("app.adapters.crunch_adapter.settings.WORDLIST_ARTIFACT_DIR", str(tmp_path))
    adapter = CrunchAdapter()
    cmd = adapter.build_command(
        "local",
        {"min": 4, "max": 6, "charset": "abc123", "output_filename": "crunch_out.txt"},
    )
    assert isinstance(cmd, list)
    assert all("shell" not in str(token).lower() for token in cmd)
    assert cmd[1:4] == ["4", "6", "abc123"]
    assert "-o" in cmd
    assert str(Path(tmp_path) / "crunch_out.txt") in cmd


def test_crunch_requires_min_max_charset():
    adapter = CrunchAdapter()
    with pytest.raises(ValueError):
        adapter.build_command("local", {"min": 4})


def test_crunch_skips_scope_validation(monkeypatch, test_scope):
    adapter = CrunchAdapter()
    assert adapter.requires_network is False

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("ScopeEngine.validate_target must not be called for offline Crunch")

    monkeypatch.setattr(ScopeEngine, "validate_target", fail_if_called)
    allowed, _ = adapter.validate_scope(test_scope, "local", {"min": 4, "max": 4, "charset": "ab"})
    assert allowed is True


def test_crunch_mock_and_parse(monkeypatch, tmp_path):
    monkeypatch.setattr("app.adapters.crunch_adapter.settings.WORDLIST_ARTIFACT_DIR", str(tmp_path))
    adapter = CrunchAdapter()
    output, findings = adapter.generate_mock_results(
        "local", {"min": 4, "max": 5, "charset": "abc"}
    )
    assert "[DEMO / MOCK]" in output
    assert str(tmp_path) in output
    assert len(findings) == 1
    assert len(adapter.parse_output(output)) == 1
