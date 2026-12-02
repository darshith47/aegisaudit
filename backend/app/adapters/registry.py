from typing import Any, Dict, List, Optional

from app.adapters.base import BaseEngineAdapter
from app.adapters.cewl_adapter import CewlAdapter
from app.adapters.crowbar_adapter import CrowbarAdapter
from app.adapters.crunch_adapter import CrunchAdapter
from app.adapters.hashcat_adapter import HashcatAdapter
from app.adapters.hashid_adapter import HashIdAdapter
from app.adapters.hydra_adapter import HydraAdapter
from app.adapters.john_adapter import JohnAdapter
from app.adapters.medusa_adapter import MedusaAdapter
from app.adapters.ncrack_adapter import NcrackAdapter
from app.adapters.nth_adapter import NthAdapter
from app.adapters.patator_adapter import PatatorAdapter


class EngineRegistry:
    """Centralized Security Engine Registry & Engine Matrix Provider."""

    def __init__(self) -> None:
        self._adapters: Dict[str, BaseEngineAdapter] = {
            "hashcat": HashcatAdapter(),
            "john": JohnAdapter(),
            "hydra": HydraAdapter(),
            "medusa": MedusaAdapter(),
            "ncrack": NcrackAdapter(),
            "patator": PatatorAdapter(),
            "crowbar": CrowbarAdapter(),
            "nth": NthAdapter(),
            "hashid": HashIdAdapter(),
            "cewl": CewlAdapter(),
            "crunch": CrunchAdapter(),
        }

    def get_adapter(self, engine_name: str) -> Optional[BaseEngineAdapter]:
        """Get implementation adapter for supported engine name."""
        return self._adapters.get(engine_name.lower())

    def get_engine_matrix(self) -> List[Dict[str, Any]]:
        """Return full Engine Matrix showing Implemented vs Planned engines."""
        matrix = [
            {
                "engine": "Hashcat",
                "category": "Password Audit",
                "status": "Implemented",
                "network": "No",
                "scope": "N/A",
            },
            {
                "engine": "John",
                "category": "Password Audit",
                "status": "Implemented",
                "network": "No",
                "scope": "N/A",
            },
            {
                "engine": "Hydra",
                "category": "Authentication",
                "status": "Implemented",
                "network": "Yes",
                "scope": "Required",
            },
            {
                "engine": "Medusa",
                "category": "Authentication",
                "status": "Implemented",
                "network": "Yes",
                "scope": "Required",
            },
            {
                "engine": "Ncrack",
                "category": "Authentication",
                "status": "Implemented",
                "network": "Yes",
                "scope": "Required",
            },
            {
                "engine": "Patator",
                "category": "Authentication",
                "status": "Implemented",
                "network": "Yes",
                "scope": "Required",
            },
            {
                "engine": "Crowbar",
                "category": "Authentication",
                "status": "Implemented",
                "network": "Yes",
                "scope": "Required",
            },
            {
                "engine": "Name-That-Hash",
                "category": "Identification",
                "status": "Implemented",
                "network": "No",
                "scope": "N/A",
            },
            {
                "engine": "Hashid",
                "category": "Identification",
                "status": "Implemented",
                "network": "No",
                "scope": "N/A",
            },
            {
                "engine": "CeWL",
                "category": "Wordlist Gen",
                "status": "Implemented",
                "network": "Yes",
                "scope": "Required",
            },
            {
                "engine": "Crunch",
                "category": "Wordlist Gen",
                "status": "Implemented",
                "network": "No",
                "scope": "N/A",
            },
            {
                "engine": "Pack",
                "category": "Analysis",
                "status": "Planned",
                "network": "No",
                "scope": "N/A",
            },
            {
                "engine": "Mentalist",
                "category": "Wordlist",
                "status": "Planned",
                "network": "No",
                "scope": "N/A",
            },
            {
                "engine": "Nmap",
                "category": "Scope Verification",
                "status": "Planned",
                "network": "Yes",
                "scope": "Required",
            },
        ]
        return matrix


engine_registry = EngineRegistry()
