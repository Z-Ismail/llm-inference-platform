"""Streams one chat completion and times it."""
from __future__ import annotations

import json
import time

import httpx

from .stats import Result


async def stream_chat(client: httpx.AsyncClient, url: str, model: str, prompt: str, max_tokens: int) -> Result:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
        "stream": True,
        "stream_options": {"include_usage": True},
        # Qwen3 thinks by default; benchmarks measure plain answers.
        "chat_template_kwargs": {"enable_thinking": False},
    }
    start = time.perf_counter()
    ttft = None
    usage = {}
    chunks = 0
    try:
        async with client.stream("POST", url, json=body) as resp:
            if resp.status_code != 200:
                await resp.aread()
                return Result(ok=False, status=resp.status_code, latency_s=time.perf_counter() - start)
            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data = line[6:]
                if data == "[DONE]":
                    break
                event = json.loads(data)
                if event.get("usage"):
                    usage = event["usage"]
                for choice in event.get("choices", []):
                    if choice.get("delta", {}).get("content"):
                        chunks += 1
                        if ttft is None:
                            ttft = time.perf_counter() - start
    except (httpx.HTTPError, json.JSONDecodeError) as exc:
        return Result(ok=False, error=type(exc).__name__, latency_s=time.perf_counter() - start)
    return Result(
        ok=True,
        ttft_s=ttft,
        latency_s=time.perf_counter() - start,
        prompt_tokens=usage.get("prompt_tokens", 0),
        output_tokens=usage.get("completion_tokens", chunks),
        status=200,
    )
