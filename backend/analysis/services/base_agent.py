import json
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Shared base for all LLM analysis agents.

    Subclasses implement _call_text() and _call_image() to return the raw
    response string; this class handles fence-stripping, JSON parsing, and
    agent tagging so that logic lives in exactly one place.
    """

    AGENT_NAME: str = ''

    @abstractmethod
    def _call_text(self, text: str) -> str:
        """Return raw LLM response text for article analysis."""

    @abstractmethod
    def _call_image(self, image_b64: str, mime_type: str) -> str:
        """Return raw LLM response text for image analysis."""

    def _parse(self, raw: str) -> dict:
        """Strip optional markdown fences, parse JSON, tag with agent name."""
        cleaned = raw.strip()
        if cleaned.startswith('```'):
            cleaned = cleaned.split('\n', 1)[-1].rsplit('```', 1)[0]
        result = json.loads(cleaned.strip())
        result['agent'] = self.AGENT_NAME
        return result

    def analyze(self, text: str) -> dict:
        return self._parse(self._call_text(text))

    def analyze_image(self, image_b64: str, mime_type: str) -> dict:
        return self._parse(self._call_image(image_b64, mime_type))
