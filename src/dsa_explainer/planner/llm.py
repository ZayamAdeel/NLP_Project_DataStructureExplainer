"""Thin Gemini wrapper. Structured output via a Pydantic response schema + retry on rate limits."""
from __future__ import annotations

import os
import time
from typing import TypeVar

from pydantic import BaseModel

from ..config import gemini_model

T = TypeVar("T", bound=BaseModel)


class LLMUnavailable(RuntimeError):
    pass


class GeminiClient:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise LLMUnavailable("GEMINI_API_KEY is not set")
        try:
            from google import genai
        except ImportError as e:  # pragma: no cover
            raise LLMUnavailable("google-genai is not installed") from e
        self._genai = genai
        self.client = genai.Client(api_key=key)
        self.model = model or gemini_model()

    def generate(self, system: str, prompt: str, schema: type[T], retries: int = 3) -> T:
        from google.genai import types

        cfg = types.GenerateContentConfig(
            system_instruction=system, response_mime_type="application/json",
            response_schema=schema, temperature=0.4,
        )
        last: Exception | None = None
        for attempt in range(retries):
            try:
                resp = self.client.models.generate_content(model=self.model, contents=prompt, config=cfg)
                return schema.model_validate_json(resp.text)
            except Exception as e:  # network, quota, bad JSON ...
                last = e
                time.sleep(2 ** attempt)
        raise LLMUnavailable(f"Gemini call failed: {last}")


def get_client() -> GeminiClient | None:
    try:
        return GeminiClient()
    except LLMUnavailable:
        return None
