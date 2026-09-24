from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


LOCAL_LLM_BASE_URL = "MYAGENT_LOCAL_LLM_BASE_URL"
LOCAL_LLM_MODEL = "MYAGENT_LOCAL_LLM_MODEL"
LOCAL_LLM_TIMEOUT = "MYAGENT_LOCAL_LLM_TIMEOUT_SECONDS"
DEFAULT_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.2"
DEFAULT_TIMEOUT_SECONDS = 8.0


@runtime_checkable
class LocalLLMInterpreter(Protocol):
    def interpret(self, *, text: str) -> dict[str, Any]:
        ...


@dataclass(frozen=True, slots=True)
class OllamaLocalLLMInterpreter:
    """Local-only semantic interpreter using Ollama's native HTTP API.

    The interpreter has no Action, Workspace, Provider or execution authority.
    It returns untrusted JSON which must be validated by the semantic layer.
    """

    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS

    @classmethod
    def from_environment(cls) -> "OllamaLocalLLMInterpreter":
        base_url = os.getenv(LOCAL_LLM_BASE_URL, DEFAULT_BASE_URL).strip().rstrip("/")
        model = os.getenv(LOCAL_LLM_MODEL, DEFAULT_MODEL).strip()
        raw_timeout = os.getenv(LOCAL_LLM_TIMEOUT, str(DEFAULT_TIMEOUT_SECONDS))
        try:
            timeout = float(raw_timeout)
        except ValueError:
            timeout = DEFAULT_TIMEOUT_SECONDS
        if timeout <= 0:
            timeout = DEFAULT_TIMEOUT_SECONDS
        return cls(
            base_url=base_url or DEFAULT_BASE_URL,
            model=model or DEFAULT_MODEL,
            timeout_seconds=min(timeout, 30.0),
        )

    def interpret(self, *, text: str) -> dict[str, Any]:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")

        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "messages": [
                {
                    "role": "system",
                    "content": self._system_prompt(),
                },
                {
                    "role": "user",
                    "content": text.strip(),
                },
            ],
        }
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"local LLM unavailable: {exc}") from exc

        try:
            envelope = json.loads(body)
            content = envelope["message"]["content"]
            result = json.loads(content)
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise RuntimeError("local LLM returned an invalid JSON response") from exc

        if not isinstance(result, dict):
            raise RuntimeError("local LLM response must be a JSON object")
        return result

    @staticmethod
    def _system_prompt() -> str:
        return """You are MYAGENT's semantic interpreter. Convert arbitrary human
language into a language-independent canonical intent graph. Do not execute
anything and do not emit prose.

Return JSON only:
{
  "language": "ISO-like language tag or unknown",
  "confidence": 0.0,
  "intents": [
    {
      "kind": "create_file|create_project|write_file|delete_file|move_file|create_directory|list_files|search_files|command|computer_use|unknown",
      "parameters": {},
      "constraints": {},
      "depends_on": []
    }
  ]
}

Rules:
- Preserve user-supplied paths and literal content exactly when known.
- Extract every independently actionable intent, not only the first sentence.
- Represent entities, constraints and dependencies inside the corresponding
  parameters/constraints fields.
- Never invent missing required values. Use an empty value and lower confidence
  when a required slot is unknown.
- Treat the result as untrusted semantic data; never output executable shell
  syntax unless the user explicitly requested a command.
- If the request is ambiguous, return an empty intents array with confidence
  below 0.5.
"""
