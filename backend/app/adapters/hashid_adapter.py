from typing import Any, Dict, List, Tuple

from app.adapters.base import BaseEngineAdapter
from app.config import settings
from app.models.scope import Scope


class HashIdAdapter(BaseEngineAdapter):
    """Hash-Identifier Offline Cryptographic Digest Classifier Adapter.

    Assumption: Kali Linux's `hash-identifier` binary reads the target hash from stdin
    interactively (`input=target + "\\n"` in subprocess dispatch) rather than CLI positional args.
    """

    def __init__(self) -> None:
        super().__init__(name="Hash-Identifier", category="Identification", requires_network=False)

    def validate_scope(
        self, scope: Scope, target: str, parameters: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """Offline identification does not connect to remote hosts; skip scope checks."""
        return True, "Offline Hash-Identifier skips network target scope validation."

    def build_command(self, target: str, parameters: Dict[str, Any]) -> List[str]:
        # `hash-identifier` reads the digest from stdin (`input=f"{target}\\n"`)
        return [settings.HASHID_PATH]

    def parse_output(self, raw_output: str) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []
        candidates: List[str] = []
        for line in raw_output.strip().splitlines():
            clean = line.strip()
            if clean.startswith("[+]"):
                candidates.append(clean.removeprefix("[+]").strip())

        if candidates:
            findings.append(
                {
                    "title": "Hash Type Classified (Hash-Identifier)",
                    "severity": "INFO",
                    "vulnerability_type": "Hash Identification",
                    "target": candidates[0],
                    "details": f"Possible hash formats detected: {', '.join(candidates)}",
                    "remediation": (
                        "Audit password storage implementations to ensure slow, salted KDFs "
                        "(Argon2id, bcrypt, scrypt) are enforced."
                    ),
                }
            )
        return findings

    def generate_mock_results(
        self, target: str, parameters: Dict[str, Any]
    ) -> Tuple[str, List[Dict[str, Any]]]:
        mock_output = (
            "[DEMO / MOCK] Hash-Identifier v1.2 initialized (stdin input).\n"
            f"[DEMO / MOCK] HASH: {target}\n"
            "[DEMO / MOCK] Possible Hashs:\n"
            "[+] MD5\n"
            "[+] Domain Cached Credentials\n"
            "[DEMO / MOCK] Hash-Identifier classification finished."
        )

        findings = [
            {
                "title": "[DEMO / MOCK] Hash Type Classified (Hash-Identifier)",
                "severity": "INFO",
                "vulnerability_type": "Hash Identification",
                "target": target,
                "details": "Simulated Audit Result: Likely hash types identified: MD5, Domain Cached Credentials.",
                "remediation": "Upgrade legacy weak hash algorithms to salted bcrypt or Argon2id.",
            }
        ]
        return mock_output, findings
