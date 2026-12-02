from pathlib import Path

from app.adapters.cewl_adapter import CewlAdapter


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


def test_cewl_enforces_scope_validation(test_scope):
    adapter = CewlAdapter()
    assert adapter.requires_network is True

    rejected, reason = adapter.validate_scope(
        test_scope, "8.8.8.8", {"port": 80, "service": "http"}
    )
    assert rejected is False
    assert "OUT-OF-SCOPE" in reason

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
