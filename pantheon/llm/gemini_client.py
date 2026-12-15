"""Google Gemini chat compatibility and native Nano Banana image generation."""

import re
from types import SimpleNamespace

import httpx

from pantheon.llm.openai_client import OpenAIClient

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
GEMINI_DEFAULT_MODEL = "gemini-4-hydrogen"
# Gemini's output budget includes thinking tokens, even on a short probe.
GEMINI_PROBE_OPTIONS = {"max_tokens": 2048, "reasoning_effort": "low"}


def analyze_files(api_key: str, model: str, blocks: list, system: str, maximum: int):
    """One stateless Gemini interaction. Only return the final model's visible text."""
    base = GEMINI_BASE_URL.removesuffix('/openai')
    result = httpx.post(
        f'{base}/interactions',
        headers={'x-goog-api-key': api_key, 'Api-Revision': '2026-05-20'},
        json={'model': model, 'input': blocks, 'system_instruction': system,
              'generation_config': {'max_output_tokens': maximum}, 'store': False},
        timeout=120.0,
    )
    result.raise_for_status()
    payload = result.json()
    counts = payload.get('usage') or {}
    output = counts.get('total_output_tokens')
    if output is not None:
        output += counts.get('total_thought_tokens') or 0
    usage = SimpleNamespace(input_tokens=counts.get('total_input_tokens'), output_tokens=output,
                            cache_read_input_tokens=counts.get('total_cached_tokens'))
    text = ''
    if payload.get('status') == 'completed':
        for step in reversed(payload.get('steps') or []):
            if step.get('type') == 'model_output':
                text = '\n'.join(part['text'] for part in step.get('content', [])
                                 if part.get('type') == 'text' and part.get('text')).strip()
                break
    return SimpleNamespace(usage=usage, output_text=text)


def generate_nano_banana(api_key: str, model: str, prompt: str, ratio: str):
    """One native image request. Never retry billed work through a second endpoint."""
    if not re.fullmatch(r'gemini-nano-banana-[a-zA-Z0-9._-]+', model):
        raise ValueError('Invalid Nano Banana model ID.')
    base = GEMINI_BASE_URL.removesuffix('/openai')
    result = httpx.post(
        f'{base}/models/{model}:generateContent',
        headers={'x-goog-api-key': api_key},
        json={'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
              'generationConfig': {'responseModalities': ['IMAGE'], 'imageConfig': {'aspectRatio': ratio}}},
        timeout=120.0,
    )
    result.raise_for_status()
    payload = result.json()
    counts = payload.get('usageMetadata') or {}
    output = counts.get('candidatesTokenCount')
    if output is not None:
        output += counts.get('thoughtsTokenCount', 0)
    usage = SimpleNamespace(input_tokens=counts.get('promptTokenCount'), output_tokens=output)
    # Intermediate thought images are never user-facing artifacts.
    for candidate in payload.get('candidates') or []:
        for part in candidate.get('content', {}).get('parts', []):
            blob = part.get('inlineData') or {}
            if not part.get('thought') and blob.get('data') and blob.get('mimeType', '').startswith('image/'):
                return SimpleNamespace(usage=usage), blob['data']
    return SimpleNamespace(usage=usage), None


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
