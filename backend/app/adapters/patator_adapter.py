import sys
from typing import Any, Dict, List, Tuple

from app.adapters.base import BaseEngineAdapter
from app.config import settings

ALLOWED_PATATOR_PROTOCOLS = {
    "ssh",
    "ftp",
    "http",
    "rdp",
    "mysql",
    "mssql",
    "vnc",
    "pop3",
    "imap",
    "smtp",
    "telnet",
    "web-form",
}
ALLOWED_PATATOR_MODULES = ALLOWED_PATATOR_PROTOCOLS | {
    f"{proto}_login" for proto in ALLOWED_PATATOR_PROTOCOLS
}


class PatatorAdapter(BaseEngineAdapter):
    """Patator Multi-Purpose Brute-Forcer Assessment Adapter."""

    default_protocol = "ssh"

    def __init__(self) -> None:
        super().__init__(name="Patator", category="Authentication", requires_network=True)

    def build_command(self, target: str, parameters: Dict[str, Any]) -> List[str]:
        resolved_target, port, protocol = self.resolve_network_tuple(target, parameters)
        if port is None:
            raise ValueError("Patator requires an explicit authorized port.")

        service = self.reject_option_injection(protocol or "ssh", "service").lower()
        raw_module = str(parameters.get("module") or f"{service}_login").strip().lower()
        module = self.reject_option_injection(raw_module, "module")
        if module not in ALLOWED_PATATOR_MODULES:
            raise ValueError(
                f"Patator module '{module}' is not in the authorized module allowlist."
            )

        safe_target = self.reject_option_injection(resolved_target, "target")
        user = self.reject_option_injection(str(parameters.get("username", "admin")), "username")
        wordlist = self.validate_safe_file_path(
            str(parameters.get("wordlist", settings.WORDLIST_PATH)), "wordlist"
        )
        ignore_rule = self.reject_option_injection(
            str(parameters.get("ignore", "fgrep=Authentication failed")), "ignore"
        )

        # conservative default to avoid alerting targets or dropping connections; expose via settings later.
        concurrency = 4
        return [
            sys.executable,
            "-m",
            "patator",
            module,
            f"host={safe_target}",
            f"port={port}",
            f"user={user}",
            "password=FILE0",
            f"0={wordlist}",
            "-x",
            f"ignore:{ignore_rule}",
            f"--threads={concurrency}",
        ]

    def parse_output(self, raw_output: str) -> List[Dict[str, Any]]:
        findings: List[Dict[str, Any]] = []
        for line in raw_output.strip().splitlines():
            if "| 0" in line or "mesg=" in line.lower() and "failed" not in line.lower():
                findings.append(
                    {
                        "title": "Valid Network Credentials Identified (Patator)",
                        "severity": "CRITICAL",
                        "vulnerability_type": "Weak Service Authentication",
                        "target": line.strip(),
                        "details": f"Patator identified accepted credential pair: {line.strip()}",
                        "remediation": (
                            "Enforce lockout policies, MFA, and non-default administrative credentials."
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
            f"[DEMO / MOCK] Patator module {service}_login targeting {target}:{port}.\n"
            "[DEMO / MOCK] Scope validation check passed prior to dispatch.\n"
            f"[DEMO / MOCK] 0.12s | 200 | 0 | admin:Password123! | mesg=Login successful\n"
            "[DEMO / MOCK] Patator execution completed."
        )

        findings = [
            {
                "title": f"[DEMO / MOCK] Weak {service.upper()} Credentials (Patator)",
                "severity": "CRITICAL",
                "vulnerability_type": "Weak Service Authentication",
                "target": f"{target}:{port}",
                "details": (
                    f"Simulated Audit Result: Patator {service}_login matched "
                    "'admin:Password123!'."
                ),
                "remediation": (
                    "Require strong credentials, account lockout, and key-based or MFA access."
                ),
            }
        ]
        return mock_output, findings
