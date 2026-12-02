import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from app.config import settings
from app.core.scope_engine import ScopeEngine
from app.models.scope import Scope


class BaseEngineAdapter(ABC):
    """Abstract Base Class for Security Engine Adapters."""

    default_protocol: Optional[str] = None

    def __init__(self, name: str, category: str, requires_network: bool = False) -> None:
        self.name = name
        self.category = category
        self.requires_network = requires_network

    @staticmethod
    def reject_option_injection(value: str, field_name: str) -> str:
        """Reject empty strings or leading '-' values that act as CLI flags."""
        clean = value.strip()
        if not clean:
            raise ValueError(f"Parameter '{field_name}' cannot be empty.")
        if clean.startswith("-"):
            raise ValueError(
                f"Parameter '{field_name}' cannot start with '-' (CLI option injection rejected)."
            )
        return clean

    @staticmethod
    def validate_safe_file_path(raw_path: str, field_name: str = "wordlist") -> str:
        """Verify file path stays within approved wordlist/artifact directories and size cap."""
        clean = raw_path.strip()
        if not clean:
            raise ValueError(f"File path parameter '{field_name}' cannot be empty.")
        if ".." in Path(clean).parts:
            raise ValueError(f"Path traversal ('..') rejected in '{field_name}'.")

        real_target = os.path.realpath(clean)
        real_target_path = Path(real_target)
        allowed_roots = [
            Path(os.path.realpath(settings.WORDLIST_ARTIFACT_DIR)),
            Path(os.path.realpath(os.path.dirname(settings.WORDLIST_PATH))),
        ]
        if not any(real_target_path.is_relative_to(root) for root in allowed_roots):
            raise ValueError(
                f"Path '{raw_path}' for '{field_name}' is outside allowed wordlist directories."
            )

        if os.path.isfile(real_target):
            max_bytes = settings.MAX_WORDLIST_SIZE_MB * 1024 * 1024
            if os.path.getsize(real_target) > max_bytes:
                raise ValueError(
                    f"File '{real_target}' exceeds MAX_WORDLIST_SIZE_MB ({settings.MAX_WORDLIST_SIZE_MB} MB)."
                )
        return real_target

    def resolve_network_tuple(
        self, target: str, parameters: Dict[str, Any]
    ) -> Tuple[str, Optional[int], Optional[str]]:
        """Resolve the exact (target, port, protocol) tuple used by both ScopeEngine and build_command."""
        clean_target = target.strip()
        raw_port = parameters.get("port")
        port: Optional[int] = int(raw_port) if raw_port is not None else None
        inferred_proto: Optional[str] = None

        if "://" in clean_target:
            parsed = urlparse(clean_target)
            clean_target = parsed.hostname or clean_target
            if parsed.scheme:
                inferred_proto = parsed.scheme.lower()
            if port is None:
                port = parsed.port
                if port is None and inferred_proto == "http":
                    port = 80
                elif port is None and inferred_proto == "https":
                    port = 443
        elif ":" in clean_target and not clean_target.startswith("[") and "/" not in clean_target:
            host_part, maybe_port = clean_target.split(":", 1)
            if maybe_port.isdigit():
                clean_target = host_part
                if port is None:
                    port = int(maybe_port)

        raw_proto = (
            parameters.get("protocol")
            or parameters.get("service")
            or inferred_proto
            or self.default_protocol
        )
        protocol = str(raw_proto).strip().lower() if raw_proto else None
        return clean_target, port, protocol

    def validate_scope(
        self, scope: Scope, target: str, parameters: Dict[str, Any]
    ) -> Tuple[bool, str]:
        """Validate if the engine operation against the target is within authorized scope."""
        if not self.requires_network:
            return True, f"Offline {self.name} engine skips network target scope validation."

        try:
            resolved_target, resolved_port, resolved_protocol = self.resolve_network_tuple(
                target, parameters
            )
        except ValueError as exc:
            return False, f"Invalid target/port parameters: {exc}"

        if resolved_port is None:
            return False, f"Network engine '{self.name}' requires an explicit authorized port."

        return ScopeEngine.validate_target(
            scope=scope,
            target=resolved_target,
            port=resolved_port,
            protocol=resolved_protocol,
        )

    @abstractmethod
    def build_command(self, target: str, parameters: Dict[str, Any]) -> List[str]:
        """Construct safe command-line arguments list (never a raw shell string)."""
        pass

    @abstractmethod
    def parse_output(self, raw_output: str) -> List[Dict[str, Any]]:
        """Parse raw security tool output into structured findings."""
        pass

    @abstractmethod
    def generate_mock_results(
        self, target: str, parameters: Dict[str, Any]
    ) -> Tuple[str, List[Dict[str, Any]]]:
        """Generate safe, synthetic mock results clearly tagged with DEMO / MOCK."""
        pass
