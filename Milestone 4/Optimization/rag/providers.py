import re
import time
import requests


class CloudUnavailable(RuntimeError):
    """The caller can use a task-specific local fallback."""


class WorkersAI:
    model = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"

    def __init__(self, account: str, token: str):
        self.url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{self.model}"
        self.token = token
        self.retry_after = 0.0

    def generate(self, system: str, prompt: str, temperature: float) -> str:
        if time.monotonic() < self.retry_after:
            raise CloudUnavailable("Workers AI temporarily unavailable.")
        try:
            response = requests.post(
                self.url, headers={"Authorization": f"Bearer {self.token}"},
                json={"messages": [{"role": "system", "content": system},
                                   {"role": "user", "content": prompt}],
                      "max_tokens": 1500, "temperature": temperature},
                timeout=(3, 15), allow_redirects=False,
            )
            response.raise_for_status()
            data = response.json()
            result = data["result"]
            text = result["response"]
            if not data["success"] or not isinstance(text, str) or not text.strip() or result.get("finish_reason") == "length":
                raise ValueError("Unusable completion")
            return text.strip()
        except (requests.RequestException, ValueError, KeyError, TypeError):
            # Avoid tying up Render workers on repeated outages or exhausted quota.
            self.retry_after = time.monotonic() + 60
            raise CloudUnavailable("Workers AI request failed.") from None


class Gemini:
    """Google's generateContent API. Keep credentials out of URLs and errors."""

    def __init__(self, key: str, model: str):
        if not re.fullmatch(r"gemini-[A-Za-z0-9.-]+", model):
            raise ValueError("GEMINI_MODEL_NAME must be a Gemini model ID.")
        self.key = key
        self.model = model
        self.retry_after = 0.0

    def generate(self, system: str, prompt: str, temperature: float) -> str:
        if time.monotonic() < self.retry_after:
            raise CloudUnavailable("Gemini temporarily unavailable.")
        try:
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
                headers={"x-goog-api-key": self.key},
                json={"systemInstruction": {"parts": [{"text": system}]},
                      "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                      "generationConfig": {"maxOutputTokens": 2048, "temperature": temperature}},
                timeout=(3, 20), allow_redirects=False,
            )
            response.raise_for_status()
            candidate = response.json()["candidates"][0]
            if candidate.get("finishReason") != "STOP":
                raise CloudUnavailable("Gemini did not return a complete answer.")
            parts = candidate["content"]["parts"]
            text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
            if not text:
                raise CloudUnavailable("Gemini returned no answer.")
            return text
        except requests.RequestException as exc:
            self.retry_after = time.monotonic() + 60
            status = exc.response.status_code if exc.response is not None else "connection error"
            raise CloudUnavailable(f"Gemini unavailable ({status}).") from None
        except (ValueError, KeyError, TypeError, AttributeError, IndexError):
            raise CloudUnavailable("Gemini returned no usable answer.") from None
