from pathlib import Path
from typing import Any, Dict, List, Tuple

from app.adapters.base import BaseEngineAdapter
from app.config import settings
from app.models.scope import Scope


class CrunchAdapter(BaseEngineAdapter):
    """Crunch Pattern & Charset Wordlist Generator Adapter."""

    def __init__(self) -> None:
        super().__init__(name="Crunch", category="Wordlist Gen", requires_network=False)

    def validate_scope(
        self, scope: Scope, target: str, parameters: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """Offline wordlist generation does not touch remote hosts; skip scope checks."""
        return True, "Offline Crunch wordlist generation skips network target scope validation."

    def resolve_output_path(self, parameters: Dict[str, Any]) -> str:
        raw_name = str(parameters.get("output_filename") or "crunch_wordlist.txt")
        safe_name = Path(raw_name).name or "crunch_wordlist.txt"
        return str(Path(settings.WORDLIST_ARTIFACT_DIR) / safe_name)

    def build_command(self, target: str, parameters: Dict[str, Any]) -> List[str]:
        if "min" not in parameters or "max" not in parameters or not parameters.get("charset"):
            raise ValueError("Crunch requires 'min', 'max', and 'charset' job parameters.")

        min_len = int(parameters["min"])
        max_len = int(parameters["max"])
        charset = str(parameters["charset"])
        if min_len < 1 or max_len < min_len:
            raise ValueError("Crunch requires 1 <= min <= max.")

        outfile = self.resolve_output_path(parameters)
        return [
            settings.CRUNCH_PATH,
            str(min_len),
            str(max_len),
            charset,
            "-o",
            outfile,
        ]

    def parse_output(self, raw_output: str) -> List[Dict[str, Any]]:
        if not raw_output.strip():
            return []
        return [
            {
                "title": "Charset Wordlist Generated (Crunch)",
                "severity": "INFO",
                "vulnerability_type": "Wordlist Generation",
                "target": "local-artifact",
                "details": raw_output.strip(),
                "remediation": "Increase minimum password length and character-space entropy beyond predictable patterns.",
            }
        ]

    def generate_mock_results(
        self, target: str, parameters: Dict[str, Any]
    ) -> Tuple[str, List[Dict[str, Any]]]:
        min_len = parameters.get("min", 4)
        max_len = parameters.get("max", 6)
        charset = parameters.get("charset", "abc123")
        outfile = self.resolve_output_path(parameters)

        mock_output = (
            f"[DEMO / MOCK] Crunch v3.6 generating length {min_len}..{max_len} "
            f"using charset '{charset}'.\n"
            f"[DEMO / MOCK] Output target path: {outfile}\n"
            "[DEMO / MOCK] Crunch wordlist generation finished."
        )

        findings = [
            {
                "title": "[DEMO / MOCK] Charset Wordlist Generated (Crunch)",
                "severity": "INFO",
                "vulnerability_type": "Wordlist Generation",
                "target": target or "local-artifact",
                "details": (
                    f"Simulated Audit Result: Generated charset wordlist ({min_len}-{max_len} chars) "
                    f"at {outfile}."
                ),
                "remediation": "Enforce minimum 14+ character passphrases so small charset attacks remain infeasible.",
            }
        ]
        return mock_output, findings
