import os
import tempfile
import uuid
from typing import Any, Dict, List, Tuple

from app.adapters.base import BaseEngineAdapter
from app.config import settings


class MedusaAdapter(BaseEngineAdapter):
    """Medusa Parallelized Network Authentication Assessment Adapter."""

    default_protocol = "ssh"

    def __init__(self) -> None:
        super().__init__(name="Medusa", category="Authentication", requires_network=True)

    def build_command(self, target: str, parameters: Dict[str, Any]) -> List[str]:
        resolved_target, port, protocol = self.resolve_network_tuple(target, parameters)
        if port is None:
            raise ValueError("Medusa requires an explicit authorized port.")

        service = self.reject_option_injection(protocol or "ssh", "service").lower()
        user = self.reject_option_injection(str(parameters.get("username", "admin")), "username")
        safe_target = self.reject_option_injection(resolved_target, "target")
        wordlist = self.validate_safe_file_path(
            str(parameters.get("wordlist", settings.WORDLIST_PATH)), "wordlist"
        )
        raw_output_file = parameters.get("output_file")
        filename = (
            os.path.basename(str(raw_output_file))
            if raw_output_file
            else f"aegisaudit_medusa_{uuid.uuid4().hex[:8]}.log"
        )
        output_file = os.path.join(tempfile.gettempdir(), filename)

        # conservative default to avoid alerting targets or dropping connections; expose via settings later.
        concurrency = 4
        return [
            settings.MEDUSA_PATH,
            "-h",
            safe_target,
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
