import os
from typing import Dict, Any


class GroqClientStub:
    """Optional thin wrapper to call the full Groq integration if available.

    In this local scaffold we keep it minimal and optional. If you want full
    capabilities, import from `online_payment_fraud/groq_ai_integration.py` and
    forward calls. This stub avoids a hard dependency for local inference.
    """

    def __init__(self) -> None:
        self.enabled = bool(os.getenv("GROQ_API_KEY"))

    def explain(self, transaction: Dict[str, Any], prediction: int, confidence: float) -> str:
        if not self.enabled:
            return "AI explanation disabled (no GROQ_API_KEY)."
        return "AI explanation not implemented in local stub."


