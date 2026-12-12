"""Google Gemini through the Chat Completions compatibility endpoint."""

from pantheon.llm.openai_client import OpenAIClient

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
GEMINI_DEFAULT_MODEL = "gemini-4-hydrogen"
# Gemini's output budget includes thinking tokens, even on a short probe.
GEMINI_PROBE_OPTIONS = {"max_tokens": 2048, "reasoning_effort": "low"}


class GeminiClient(OpenAIClient):
    """Use Gemini credentials and the OpenAI-compatible chat protocol."""

    default_model = GEMINI_DEFAULT_MODEL
    provider_name = "gemini"

    def __init__(self, api_key: str = "", base_url: str | None = None) -> None:
        super().__init__(api_key=api_key, base_url=base_url or GEMINI_BASE_URL)

    def _get_client(self):
        if not self.api_key:
            raise ValueError("Gemini requires a configured GEMINI_API_KEY.")
        return super()._get_client()

    def _uses_official_openai_endpoint(self) -> bool:
        return False
