import asyncio
import json

import httpx

from loadgen.client import stream_chat


def _sse(events):
    return "".join(f"data: {json.dumps(e)}\n\n" for e in events) + "data: [DONE]\n\n"


def test_stream_chat_reads_usage_and_ttft():
    body = _sse([
        {"choices": [{"delta": {"role": "assistant"}}]},
        {"choices": [{"delta": {"content": "Hel"}}]},
        {"choices": [{"delta": {"content": "lo"}}]},
        {"choices": [], "usage": {"prompt_tokens": 9, "completion_tokens": 2}},
    ])
    transport = httpx.MockTransport(lambda req: httpx.Response(200, text=body))

    async def go():
        async with httpx.AsyncClient(transport=transport) as c:
            return await stream_chat(c, "http://x/v1/chat/completions", "m", "hi", 8)

    r = asyncio.run(go())
    assert r.ok and r.ttft_s is not None and r.ttft_s <= r.latency_s
    assert (r.prompt_tokens, r.output_tokens) == (9, 2)


def test_stream_chat_reports_http_errors():
    transport = httpx.MockTransport(lambda req: httpx.Response(503, text="busy"))

    async def go():
        async with httpx.AsyncClient(transport=transport) as c:
            return await stream_chat(c, "http://x/v1/chat/completions", "m", "hi", 8)

    r = asyncio.run(go())
    assert not r.ok and r.status == 503
