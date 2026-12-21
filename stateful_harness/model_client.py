"""OpenAI-compatible transport with per-request usage and elapsed time."""
from dataclasses import dataclass, field
from http.client import RemoteDisconnected
import json
from time import perf_counter, sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

RETRY_DELAYS = (1, 2, 4, 8)
RETRY_STATUS = {429, 500, 502, 503, 504}
TOKEN_FIELDS = ("prompt_tokens", "completion_tokens", "total_tokens")


@dataclass(frozen=True)
class ModelClient:
    base_url: str
    model: str
    temperature: float = 0
    api_key: str | None = field(default=None, repr=False)
    timeout_seconds: float = 60

    def complete(self, messages: list[dict], *, tools: list[dict] | None = None) -> dict:
        payload = {"model": self.model, "temperature": self.temperature, "messages": messages}
        if tools is not None:
            payload["tools"] = tools
        headers = {"Content-Type": "application/json", "Connection": "close"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = Request(
            f"{self.base_url.rstrip('/')}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        start = perf_counter()
        for attempt in range(len(RETRY_DELAYS) + 1):
            try:
                with urlopen(request, timeout=self.timeout_seconds) as response:
                    body = json.load(response)
                break
            except HTTPError as error:
                if error.code not in RETRY_STATUS or attempt == len(RETRY_DELAYS):
                    raise
                error.close()
            except (RemoteDisconnected, URLError, TimeoutError, OSError):
                if attempt == len(RETRY_DELAYS):
                    raise
            sleep(RETRY_DELAYS[attempt])
        usage = body.get("usage") or {}
        return {
            "message": body["choices"][0]["message"],
            "usage": {field: usage.get(field) for field in TOKEN_FIELDS},
            "latency_ms": (perf_counter() - start) * 1000,
        }
