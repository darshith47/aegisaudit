from pathlib import Path
from typing import Any, Dict, List, Tuple

from app.adapters.base import BaseEngineAdapter
from app.config import settings
from app.models.scope import Scope


class CewlAdapter(BaseEngineAdapter):
    """CeWL Custom Wordlist Generator Adapter."""

    def __init__(self) -> None:
        super().__init__(name="CeWL", category="Wordlist Gen", requires_network=False)

    def validate_scope(
        self, scope: Scope, target: str, parameters: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """Configured as offline wordlist generator in Wave 1; skip network scope checks."""
        return True, "Offline CeWL wordlist generation skips network target scope validation."

    def resolve_output_path(self, parameters: Dict[str, Any]) -> str:
        raw_name = str(parameters.get("output_filename") or "cewl_wordlist.txt")
        safe_name = Path(raw_name).name or "cewl_wordlist.txt"
        return str(Path(settings.WORDLIST_ARTIFACT_DIR) / safe_name)

    def build_command(self, target: str, parameters: Dict[str, Any]) -> List[str]:
        depth = int(parameters.get("depth", 2))
        min_word_length = int(parameters.get("min_length", 5))
        outfile = self.resolve_output_path(parameters)

        return [
            settings.CEWL_PATH,
            "-d",
            str(depth),
            "-m",
            str(min_word_length),
            "-w",
            outfile,
            target,
        ]

    def parse_output(self, raw_output: str) -> List[Dict[str, Any]]:
        lines = [line.strip() for line in raw_output.strip().splitlines() if line.strip()]
        if not lines:
            return []
        return [
            {
                "title": "Custom Dictionary Wordlist Generated (CeWL)",
                "severity": "INFO",
                "vulnerability_type": "Wordlist Generation",
                "target": lines[0],
                "details": f"CeWL generated custom wordlist telemetry ({len(lines)} output lines).",
                "remediation": "Ensure organizational passwords exclude company terms, branding, and site vocabulary.",
            }
        ]

    def generate_mock_results(
        self, target: str, parameters: Dict[str, Any]
    ) -> Tuple[str, List[Dict[str, Any]]]:
        outfile = self.resolve_output_path(parameters)
        mock_output = (
            f"[DEMO / MOCK] CeWL 5.5 initialized for target {target}.\n"
            f"[DEMO / MOCK] Extracting unique words (depth=2, min_length=5) -> {outfile}\n"
            "[DEMO / MOCK] Generated 248 custom candidate words.\n"
            "[DEMO / MOCK] CeWL wordlist generation complete."
        )

        findings = [
            {
                "title": "[DEMO / MOCK] Custom Dictionary Wordlist Generated (CeWL)",
                "severity": "INFO",
                "vulnerability_type": "Wordlist Generation",
                "target": target,
                "details": f"Simulated Audit Result: Extracted 248 domain-specific dictionary terms to {outfile}.",
                "remediation": "Block organization-specific terms and predictable site words in password filters.",
            }
        ]
        return mock_output, findings
