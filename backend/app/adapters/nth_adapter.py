import json
from typing import Any, Dict, List, Tuple

from app.adapters.base import BaseEngineAdapter
from app.config import settings
from app.models.scope import Scope


class NthAdapter(BaseEngineAdapter):
    """Name-That-Hash Offline Hash Identification Adapter."""

    def __init__(self) -> None:
        super().__init__(name="Name-That-Hash", category="Identification", requires_network=False)

    def validate_scope(
        self, scope: Scope, target: str, parameters: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """Offline identification does not connect to remote hosts; skip scope checks."""
        return True, "Offline Name-That-Hash identification skips network target scope validation."

    def build_command(self, target: str, parameters: Dict[str, Any]) -> List[str]:
        return [settings.NTH_PATH, "-t", target]

    def parse_output(self, raw_output: str) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []
        stripped = raw_output.strip()
        if not stripped:
            return findings

        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, dict):
                for hash_value, candidates in parsed.items():
                    names = [c.get("name", "Unknown") for c in candidates if isinstance(c, dict)]
                    summary = ", ".join(names) if names else "Unknown"
                    findings.append(
                        {
                            "title": "Hash Algorithm Identified (Name-That-Hash)",
                            "severity": "INFO",
                            "vulnerability_type": "Hash Identification",
                            "target": str(hash_value),
                            "details": f"Candidate algorithms: {summary}",
                            "remediation": (
                                "Verify identified hash algorithm uses modern salted key derivation "
                                "(e.g. Argon2id or bcrypt) rather than fast unsalted digests."
                            ),
                        }
                    )
                return findings
        except json.JSONDecodeError:
            pass

        for line in stripped.splitlines():
            if line.strip() and not line.startswith("["):
                findings.append(
                    {
                        "title": "Hash Algorithm Identified (Name-That-Hash)",
                        "severity": "INFO",
                        "vulnerability_type": "Hash Identification",
                        "target": line.strip(),
                        "details": line.strip(),
                        "remediation": "Verify strong salted hashing is enforced for stored credentials.",
                    }
                )
        return findings

    def generate_mock_results(
        self, target: str, parameters: Dict[str, Any]
    ) -> Tuple[str, List[Dict[str, Any]]]:
        mock_output = (
            f"[DEMO / MOCK] Name-That-Hash analyzing digest: {target}\n"
            f'{{"{target}": [{{"name": "MD5", "hashcat": 0, "john": "raw-md5"}}, '
            '{"name": "NTLM", "hashcat": 1000, "john": "nt"}]}}\n'
            "[DEMO / MOCK] Name-That-Hash analysis complete."
        )

        findings = [
            {
                "title": "[DEMO / MOCK] Hash Algorithm Identified (Name-That-Hash)",
                "severity": "INFO",
                "vulnerability_type": "Hash Identification",
                "target": target,
                "details": "Simulated Audit Result: Most likely candidates: MD5 (Hashcat 0), NTLM (Hashcat 1000).",
                "remediation": "Migrate legacy unsalted digests to Argon2id or bcrypt.",
            }
        ]
        return mock_output, findings
