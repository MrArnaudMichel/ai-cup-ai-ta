"""Small Ollama client: list models, detect thinking support, chat with token callback."""
import json
from typing import Callable

import requests

OLLAMA_BASE = "http://localhost:11434"


def list_models(base: str = OLLAMA_BASE) -> list[str]:
    r = requests.get(f"{base}/api/tags", timeout=5)
    r.raise_for_status()
    return sorted(m["name"] for m in r.json().get("models", []))


def supports_thinking(model: str, base: str = OLLAMA_BASE) -> bool:
    r = requests.post(f"{base}/api/show", json={"model": model}, timeout=10)
    r.raise_for_status()
    return "thinking" in r.json().get("capabilities", [])


def chat(model: str, messages: list[dict], temperature: float, *, think: bool | None = None,
         on_token: Callable[[str], None] | None = None, base: str = OLLAMA_BASE,
         num_ctx: int = 8192, num_predict: int = 1024) -> str:
    """Stream a chat completion into a buffer and return the full reply.

    The reply is buffered (not shown live) because the output check must run before the student sees it.
    `think=False` disables the hidden reasoning of thinking models (e.g. qwen3.5) to keep latency low.
    """
    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "options": {"temperature": temperature, "num_ctx": num_ctx, "num_predict": num_predict},
    }
    if think is not None:
        payload["think"] = think
    parts = []
    with requests.post(f"{base}/api/chat", json=payload, stream=True, timeout=300) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line:
                continue
            data = json.loads(line)
            if "error" in data:
                raise RuntimeError(data["error"])
            piece = data.get("message", {}).get("content", "")
            if piece:
                parts.append(piece)
                if on_token:
                    on_token(piece)
    return "".join(parts)
