import os
import tempfile
from typing import Any, Dict, List, Tuple

from app.adapters.base import BaseEngineAdapter
from app.config import settings


class MedusaAdapter(BaseEngineAdapter):
    """Medusa Parallelized Network Authentication Assessment Adapter."""

    def __init__(self) -> None:
        super().__init__(name="Medusa", category="Authentication", requires_network=True)

    def build_command(self, target: str, parameters: Dict[str, Any]) -> List[str]:
        service = str(parameters.get("service", "ssh")).lower()
        user = str(parameters.get("username", "admin"))
        wordlist = str(parameters.get("wordlist", settings.WORDLIST_PATH))
        port = parameters.get("port", 22)
        raw_output_file = parameters.get("output_file")
        output_file = (
            os.path.join(tempfile.gettempdir(), os.path.basename(str(raw_output_file)))
            if raw_output_file
            else os.path.join(tempfile.gettempdir(), "aegisaudit_medusa.log")
        )

        # conservative default to avoid alerting targets or dropping connections; expose via settings later.
        concurrency = 4
        return [
            settings.MEDUSA_PATH,
            "-h",
            target,
            "-u",
            user,
            "-P",
            wordlist,
            "-M",
            service,
            "-n",
            str(port),
            "-t",
            str(concurrency),
            "-f",
            "-O",
            output_file,
        ]

    def parse_output(self, raw_output: str) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []
        for line in raw_output.strip().splitlines():
            if "ACCOUNT FOUND:" in line or "[SUCCESS]" in line.upper():
                findings.append(
                    {
                        "title": "Valid Network Credentials Identified (Medusa)",
                        "severity": "CRITICAL",
                        "vulnerability_type": "Weak Service Authentication",
                        "target": line.strip(),
                        "details": f"Medusa authenticated against target service: {line.strip()}",
                        "remediation": (
                            "Disable default passwords, enforce key-based auth or MFA, "
                            "and configure connection rate limiting."
                        ),
                    }
                )
        return findings

    def generate_mock_results(
        self, target: str, parameters: Dict[str, Any]
    ) -> Tuple[str, List[Dict[str, Any]]]:
        service = str(parameters.get("service", "ssh")).upper()
        port = parameters.get("port", 22)

        mock_output = (
            f"[DEMO / MOCK] Medusa v2.2 initialized for {target}:{port} ({service}).\n"
            "[DEMO / MOCK] Scope validation check passed prior to connection.\n"
            f"[DEMO / MOCK] ACCOUNT FOUND: [{service.lower()}.mod] Host: {target} "
            "User: admin Password: Password123! [SUCCESS]\n"
            "[DEMO / MOCK] Medusa audit finished."
        )

        findings = [
            {
                "title": f"[DEMO / MOCK] Weak {service} Service Credentials (Medusa)",
                "severity": "CRITICAL",
                "vulnerability_type": "Weak Service Authentication",
                "target": f"{target}:{port}",
                "details": (
                    f"Simulated Audit Result: {service} service accepted credential pair "
                    "'admin:Password123!'."
                ),
                "remediation": (
                    f"Disable weak password authentication on {service} port {port} "
                    "and enforce key-based auth or MFA."
                ),
            }
        ]
        return mock_output, findings
