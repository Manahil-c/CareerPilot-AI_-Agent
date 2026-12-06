"""
CareerPilot AI - Multi-AI Provider Manager

Supports:
- Google Gemini
- Anthropic Claude
- OpenAI
- Local Ollama / Qwen

Features:
- Configurable provider order
- Automatic provider fallback
- Provider and model identification
- Structured JSON responses
- Backward-compatible generate_ai_json()
"""

import os
import json
import logging

import ollama
from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger(__name__)


class AIProviderManager:

    def __init__(self):

        configured = os.getenv(
            "AI_PROVIDERS",
            "gemini,ollama",
        )

        self.providers = [
            provider.strip().lower()
            for provider in configured.split(",")
            if provider.strip()
        ]

        self.ollama_model = os.getenv(
            "OLLAMA_MODEL",
            "qwen2.5:3b",
        )

        self.gemini_model = os.getenv(
            "GEMINI_MODEL",
            "gemini-2.5-flash",
        )

        self.claude_model = os.getenv(
            "CLAUDE_MODEL",
            "claude-sonnet-4-5",
        )

        self.openai_model = os.getenv(
            "OPENAI_MODEL",
            "gpt-4.1-mini",
        )

    def get_model_name(self, provider: str) -> str:
        """Return the configured model for a provider."""

        models = {
            "gemini": self.gemini_model,
            "claude": self.claude_model,
            "openai": self.openai_model,
            "ollama": self.ollama_model,
        }

        if provider not in models:
            raise ValueError(
                f"Unsupported AI provider: {provider}"
            )

        return models[provider]

    def generate_json_with_metadata(
        self,
        prompt: str,
    ) -> dict:
        """
        Generate JSON and identify the successful provider.

        Returns:
            {
                "provider": "...",
                "model": "...",
                "result": {...}
            }
        """

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError(
                "Prompt must be a non-empty string."
            )

        errors = []

        for provider in self.providers:

            try:

                logger.info(
                    "Trying AI provider: %s",
                    provider,
                )

                if provider == "gemini":
                    result = self._gemini(prompt)

                elif provider == "claude":
                    result = self._claude(prompt)

                elif provider == "openai":
                    result = self._openai(prompt)

                elif provider == "ollama":
                    result = self._ollama(prompt)

                else:
                    errors.append(
                        f"{provider}: unsupported provider"
                    )
                    continue

                if not isinstance(result, dict):
                    raise ValueError(
                        "AI response must be a JSON object."
                    )

                logger.info(
                    "AI provider successful: %s",
                    provider,
                )

                return {
                    "provider": provider,
                    "model": self.get_model_name(provider),
                    "result": result,
                }

            except Exception as exc:

                errors.append(
                    f"{provider}: {type(exc).__name__}"
                )

                logger.warning(
                    "AI provider %s failed: %s",
                    provider,
                    type(exc).__name__,
                )

        raise RuntimeError(
            "All AI providers failed: "
            + ", ".join(errors)
        )

    def generate_json(self, prompt: str) -> dict:
        """
        Backward-compatible method.

        Existing CareerPilot modules expect only
        the AI-generated JSON dictionary.
        """

        response = self.generate_json_with_metadata(
            prompt
        )

        return response["result"]

    def _gemini(self, prompt):

        from google import genai
        from google.genai import types

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY missing"
            )

        client = genai.Client(
            api_key=api_key
        )

        response = client.models.generate_content(
            model=self.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )

        return json.loads(response.text)

    def _claude(self, prompt):

        import anthropic

        api_key = os.getenv("ANTHROPIC_API_KEY")

        if not api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY missing"
            )

        client = anthropic.Anthropic(
            api_key=api_key,
            timeout=30.0,
            max_retries=0,
        )

        response = client.messages.create(
            model=self.claude_model,
            max_tokens=2000,
            messages=[
                {
                    "role": "user",
                    "content": (
                        prompt
                        + "\nReturn only a valid JSON object."
                    ),
                }
            ],
        )

        text = "".join(
            block.text
            for block in response.content
            if block.type == "text"
        )

        return json.loads(text)

    def _openai(self, prompt):

        from openai import OpenAI

        api_key = os.getenv("OPENAI_API_KEY")

        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY missing"
            )

        client = OpenAI(
            api_key=api_key,
            timeout=30.0,
            max_retries=0,
        )

        response = client.chat.completions.create(
            model=self.openai_model,
            temperature=0,
            response_format={
                "type": "json_object"
            },
            messages=[
                {
                    "role": "system",
                    "content": "Return only valid JSON.",
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )

        return json.loads(
            response.choices[0].message.content
        )

    def _ollama(self, prompt):

        response = ollama.chat(
            model=self.ollama_model,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            format="json",
            options={
                "temperature": 0,
            },
        )

        return json.loads(
            response["message"]["content"]
        )


def generate_ai_json(prompt: str) -> dict:
    """
    Existing interface used by job_analyzer
    and cv_optimizer.
    """

    manager = AIProviderManager()

    return manager.generate_json(prompt)


def generate_ai_json_with_metadata(
    prompt: str,
) -> dict:
    """
    Provider-aware interface for future caching.

    Returns the successful provider, model,
    and extracted JSON.
    """

    manager = AIProviderManager()

    return manager.generate_json_with_metadata(
        prompt
    )