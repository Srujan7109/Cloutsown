"""Small provider wrapper for the official Gemini and Groq Python SDKs."""

import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from groq import Groq


BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent
CONFIG_PATH = BACKEND_DIR / "config" / "models.json"


class LLMError(RuntimeError):
    """An LLM request could not be completed."""


def _provider_error(provider: str, model: str, key: str, exc: Exception) -> str:
    status = getattr(exc, "status_code", None)
    response = getattr(exc, "response", None)
    status = status or getattr(response, "status_code", None) or "unknown"
    message = str(getattr(exc, "message", None) or exc)
    message = re.sub(r"(?i)(bearer\s+)[^\s,;]+", r"\1[redacted]", message)
    message = message.replace(key, "[redacted]") if key else message
    message = re.sub(r"(?i)(api[_ -]?key\s*[:=]\s*)[^\s,;]+", r"\1[redacted]", message)
    message = re.sub(r"(?i)((?:access[_ -]?)?token\s*[:=]\s*)[^\s,;]+", r"\1[redacted]", message)
    return f"{provider}: model '{model}' request failed ({status}): {message}"


def _settings(provider: str) -> tuple[dict, dict]:
    try:
        settings = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        provider_settings = settings["providers"][provider]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise LLMError(f"Provider configuration is missing or invalid: {provider}.") from exc
    return settings, provider_settings


def generate_text(provider: str, prompt: str) -> tuple[str, str]:
    """Return generated text and the exact configured model name."""
    if provider not in {"gemini", "groq"}:
        raise LLMError("Provider must be 'gemini' or 'groq'.")

    load_dotenv(PROJECT_DIR / ".env", override=False)
    _, config = _settings(provider)
    key_name = config["key_env"]
    api_key = os.getenv(key_name)
    if not api_key:
        raise LLMError(f"Missing {key_name}. Add it to {PROJECT_DIR / '.env'}.")

    model = config["model"]
    timeout = config["timeout_seconds"]
    try:
        if provider == "gemini":
            client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=timeout * 1000),
            )
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            text = response.text
        else:
            client = Groq(api_key=api_key, timeout=timeout)
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                timeout=timeout,
            )
            text = response.choices[0].message.content
    except Exception as exc:
        raise LLMError(_provider_error(provider, model, api_key, exc)) from None

    if not isinstance(text, str) or not text.strip():
        raise LLMError(f"{provider} returned an empty response.")
    return text, model
