"""Optional OpenAI-compatible chat client.

The rest of the platform works without this module being configured. Keeping
model access here means a provider change does not alter parsing, retrieval,
SQL safety or evaluation code.
"""

from __future__ import annotations

import os

import requests
from dotenv import load_dotenv


class OpenAICompatibleChatClient:
    """Minimal client for a provider exposing an OpenAI-compatible chat endpoint.

    Required environment variables: ``LLM_BASE_URL``, ``LLM_API_KEY`` and
    ``LLM_MODEL``. Never put keys in source files or commit them to Git.
    """

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    @classmethod
    def from_environment(cls) -> "OpenAICompatibleChatClient | None":
        load_dotenv()
        base_url = os.getenv("LLM_BASE_URL")
        api_key = os.getenv("LLM_API_KEY")
        model = os.getenv("LLM_MODEL")
        if not all((base_url, api_key, model)):
            return None
        return cls(base_url, api_key, model)

    def complete(self, prompt: str) -> str:
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json={
                "model": self.model,
                "temperature": 0,
                "messages": [
                    {"role": "system", "content": "You are a careful evidence-grounded enterprise analyst."},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=90,
        )
        response.raise_for_status()
        payload = response.json()
        try:
            return payload["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError) as error:
            raise RuntimeError("The configured LLM returned an unexpected response format.") from error
