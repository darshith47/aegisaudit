from typing import Any, Dict, List, Tuple

from app.adapters.base import BaseEngineAdapter
from app.config import settings


class CrowbarAdapter(BaseEngineAdapter):
    """Crowbar Brute-Force Adapter (RDP, SSH Keys, OpenVPN, VNC)."""

    def __init__(self) -> None:
        super().__init__(name="Crowbar", category="Authentication", requires_network=True)

    def build_command(self, target: str, parameters: Dict[str, Any]) -> List[str]:
        service = str(parameters.get("service", "rdp")).lower()
        user = str(parameters.get("username", "admin"))
        wordlist = str(parameters.get("wordlist", settings.WORDLIST_PATH))
        port = parameters.get("port", 3389)

        # conservative default to avoid alerting targets or dropping connections; expose via settings later.
        concurrency = 4
        return [
            settings.CROWBAR_PATH,
            "-b",
            service,
            "-s",
            target,
            "-u",
            user,
            "-C",
            wordlist,
            "-p",
            str(port),
            "-c",
            str(concurrency),
        ]

    def parse_output(self, raw_output: str) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []
        for line in raw_output.strip().splitlines():
            if "SUCCESS" in line.upper() and ":" in line:
                findings.append(
                    {
                        "title": "Valid Remote Service Credentials Identified (Crowbar)",
                        "severity": "CRITICAL",
                        "vulnerability_type": "Weak Service Authentication",
                        "target": line.strip(),
                        "details": f"Crowbar authenticated successfully: {line.strip()}",
                        "remediation": (
                            "Disable password-only remote access, require NLA/MFA, "
                            "and restrict port exposure."
                        ),
                    }
                )
        return findings

    def generate_mock_results(
        self, target: str, parameters: Dict[str, Any]
    ) -> Tuple[str, List[Dict[str, Any]]]:
        service = str(parameters.get("service", "rdp")).lower()
        port = parameters.get("port", 3389)

        mock_output = (
            f"[DEMO / MOCK] Crowbar initialized (-b {service}) for {target}:{port}.\n"
            "[DEMO / MOCK] Scope validation check passed prior to connection.\n"
            f"[DEMO / MOCK] {service.upper()}-SUCCESS: {target}:{port} - admin:Password123!\n"
            "[DEMO / MOCK] Crowbar audit finished."
        )

        findings = [
            {
                "title": f"[DEMO / MOCK] Weak {service.upper()} Credentials (Crowbar)",
                "severity": "CRITICAL",
                "vulnerability_type": "Weak Service Authentication",
                "target": f"{target}:{port}",
                "details": (
                    f"Simulated Audit Result: Crowbar authenticated to {service.upper()} "
                    "with 'admin:Password123!'."
                ),
                "remediation": (
                    f"Enforce strong passwords, NLA/MFA, and network-level allowlisting on {service.upper()}."
                ),
            }
        ]
        return mock_output, findings
