"""Small Ollama client: list models, detect thinking support, chat with a token callback."""

import json
from collections.abc import Callable

import requests

from . import config


def list_models() -> list[str]:
    r = requests.get(f"{config.ollama_url()}/api/tags", timeout=5)
    r.raise_for_status()
    return sorted(m["name"] for m in r.json().get("models", []))


def supports_thinking(model: str) -> bool:
    r = requests.post(f"{config.ollama_url()}/api/show", json={"model": model}, timeout=10)
    r.raise_for_status()
    return "thinking" in r.json().get("capabilities", [])


def chat(
    model: str,
    messages: list[dict],
    temperature: float,
    *,
    think: bool | None = None,
    on_token: Callable[[str], None] | None = None,
    num_ctx: int = 8192,
    num_predict: int = 1024,
    num_gpu: int | None = None,
) -> str:
    """Stream a chat completion: each token goes to on_token, and the full reply is returned.

    The UI shows the tokens live, but in tiered mode it hides code until the output check has passed.
    `think=False` disables the hidden reasoning of thinking models (e.g. qwen3.5) to keep latency low.
    """
    payload: dict = {
        "model": model,
        "messages": messages,
        "stream": True,
        "options": {"temperature": temperature, "num_ctx": num_ctx, "num_predict": num_predict},
    }
    if num_gpu is not None:  # layers on the GPU; by default Ollama decides
        payload["options"]["num_gpu"] = num_gpu
    if think is not None:
        payload["think"] = think
    parts = []
    with requests.post(f"{config.ollama_url()}/api/chat", json=payload, stream=True, timeout=300) as r:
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
