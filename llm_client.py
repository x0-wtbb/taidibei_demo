import json
import time
from typing import Any, Dict, List
from urllib import error, request

from config import LLM_CONFIG


class LLMClientError(Exception):
    pass


class LLMClient:
    def __init__(self, config: Dict[str, Any] | None = None):
        self.config = config or LLM_CONFIG

    @property
    def enabled(self) -> bool:
        return bool(self.config.get("enabled") and self.config.get("api_key"))

    def chat_json(self, messages: List[Dict[str, str]]) -> Dict[str, Any]:
        if not self.enabled:
            raise LLMClientError("LLM mapping is disabled or API key is missing.")

        payload = {
            "model": self.config["model"],
            "messages": messages,
            "temperature": self.config.get("temperature", 0.1),
            "response_format": {"type": "json_object"},
        }
        url = self.config["base_url"].rstrip("/") + "/chat/completions"
        data = json.dumps(payload).encode("utf-8")

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config['api_key']}",
        }

        last_error = None
        for attempt in range(self.config.get("max_retries", 2) + 1):
            req = request.Request(url, data=data, headers=headers, method="POST")
            try:
                with request.urlopen(req, timeout=self.config.get("timeout", 30)) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                content = body["choices"][0]["message"]["content"]
                if isinstance(content, list):
                    content = "".join(block.get("text", "") for block in content if isinstance(block, dict))
                return json.loads(content)
            except (error.HTTPError, error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt < self.config.get("max_retries", 2):
                    time.sleep(min(2 ** attempt, 4))
                    continue
                break

        raise LLMClientError(f"LLM API request failed: {last_error}")
