from typing import Any, Dict, List, Tuple

from app.adapters.base import BaseEngineAdapter
from app.config import settings


class NcrackAdapter(BaseEngineAdapter):
    """Ncrack High-Speed Network Authentication Assessment Adapter."""

    default_protocol = "ssh"

    def __init__(self) -> None:
        super().__init__(name="Ncrack", category="Authentication", requires_network=True)

    def build_command(self, target: str, parameters: Dict[str, Any]) -> List[str]:
        resolved_target, port, protocol = self.resolve_network_tuple(target, parameters)
        if port is None:
            raise ValueError("Ncrack requires an explicit authorized port.")

        service = self.reject_option_injection(protocol or "ssh", "service").lower()
        safe_target = self.reject_option_injection(resolved_target, "target")
        if parameters.get("users_file"):
            users = self.validate_safe_file_path(str(parameters["users_file"]), "users_file")
        else:
            users = self.reject_option_injection(
                str(parameters.get("username", "admin")), "username"
            )
        wordlist = self.validate_safe_file_path(
            str(parameters.get("wordlist", settings.WORDLIST_PATH)), "wordlist"
        )

        # conservative default to avoid alerting targets or dropping connections; expose via settings later.
        concurrency = 4
        # Ncrack infers protocol module from the URI scheme (e.g. ssh://target:port), not -M
        return [
            settings.NCRACK_PATH,
            f"{service}://{safe_target}:{port}",
            "-U",
            users,
            "-P",
            wordlist,
            "--connection-limit",
            str(concurrency),
            "-f",
        ]

    def parse_output(self, raw_output: str) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []
        for line in raw_output.strip().splitlines():
            lowered = line.lower()
            if "discovered credentials" in lowered or ("'" in line and "on " in lowered):
                findings.append(
                    {
                        "title": "Valid Network Credentials Identified (Ncrack)",
                        "severity": "CRITICAL",
                        "vulnerability_type": "Weak Service Authentication",
                        "target": line.strip(),
                        "details": f"Ncrack recovered service credentials: {line.strip()}",
                        "remediation": (
                            "Rotate exposed credentials, enforce strong password policies, "
                            "and restrict administrative services."
                        ),
                    }
                )
        return findings

    def generate_mock_results(
        self, target: str, parameters: Dict[str, Any]
    ) -> Tuple[str, List[Dict[str, Any]]]:
        service = str(parameters.get("service", "ssh")).lower()
        port = parameters.get("port", 22)

        mock_output = (
            f"[DEMO / MOCK] Ncrack 0.7 initialized against {service}://{target}:{port}.\n"
            "[DEMO / MOCK] Scope validation check passed prior to connection.\n"
            f"[DEMO / MOCK] Discovered credentials for {service} on {target}:{port}: "
            "'admin' 'Password123!'\n"
            "[DEMO / MOCK] Ncrack audit completed."
        )

        findings = [
            {
                "title": f"[DEMO / MOCK] Weak {service.upper()} Credentials (Ncrack)",
                "severity": "CRITICAL",
                "vulnerability_type": "Weak Service Authentication",
                "target": f"{target}:{port}",
                "details": (
                    f"Simulated Audit Result: Ncrack discovered valid {service.upper()} "
                    "credentials 'admin:Password123!'."
                ),
                "remediation": (
                    f"Enforce SSH/key auth or MFA on {service.upper()} port {port} "
                    "and block dictionary attacks."
                ),
            }
        ]
        return mock_output, findings
