"""Open-loop load: requests arrive as a Poisson process at --rate per second."""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import time
from dataclasses import asdict
from pathlib import Path

import httpx

from .client import stream_chat
from .prompts import make_prompts
from .stats import Result, summarise, to_markdown


async def run(args: argparse.Namespace) -> list[Result]:
    rng = random.Random(args.seed)
    n = max(1, int(args.rate * args.duration))
    prompts = make_prompts(n, args.prompts, args.seed)
    url = args.base_url.rstrip("/") + "/v1/chat/completions"
    limits = httpx.Limits(max_connections=args.max_in_flight)
    async with httpx.AsyncClient(timeout=httpx.Timeout(args.timeout), limits=limits) as client:
        tasks = []
        for p in prompts:
            tasks.append(asyncio.create_task(stream_chat(client, url, args.model, p, args.max_tokens)))
            await asyncio.sleep(rng.expovariate(args.rate))
        return await asyncio.gather(*tasks)


def main() -> None:
    ap = argparse.ArgumentParser(prog="loadgen")
    ap.add_argument("--base-url", default="http://localhost:8080")
    ap.add_argument("--model", default="qwen3-0.6b")
    ap.add_argument("--rate", type=float, default=0.5, help="requests per second")
    ap.add_argument("--duration", type=float, default=60, help="seconds of arrivals")
    ap.add_argument("--max-tokens", type=int, default=64)
    ap.add_argument("--prompts", choices=["short", "shared-prefix"], default="short")
    ap.add_argument("--max-in-flight", type=int, default=64)
    ap.add_argument("--timeout", type=float, default=300)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path, help="write summary JSON here")
    ap.add_argument("--markdown", type=Path, help="append a markdown table here")
    ap.add_argument("--title", default="Load run")
    args = ap.parse_args()

    start = time.perf_counter()
    results = asyncio.run(run(args))
    summary = summarise(results, time.perf_counter() - start)
    print(json.dumps(asdict(summary), indent=2))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({"args": {k: str(v) for k, v in vars(args).items()},
                                        "summary": asdict(summary)}, indent=2))
    if args.markdown:
        with args.markdown.open("a") as fh:
            fh.write(to_markdown(summary, args.title))
    if summary.succeeded == 0:
        raise SystemExit("no request succeeded")


if __name__ == "__main__":
    main()
