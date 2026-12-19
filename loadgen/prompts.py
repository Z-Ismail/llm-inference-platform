"""Deterministic prompt sets."""
from __future__ import annotations

import random

TOPICS = [
    "how a hash map handles collisions", "why TCP uses a three-way handshake",
    "what a database index is for", "how garbage collection works in the JVM",
    "the difference between a process and a thread", "what eventual consistency means",
    "how a bloom filter can give false positives", "why columnar storage suits analytics",
    "what backpressure is in a streaming system", "how a load balancer picks a backend",
    "what a write-ahead log protects against", "why idempotent APIs matter for retries",
]

SHARED_PREFIX = (
    "You are a support assistant for an internal platform team. Answer in plain English, "
    "at most three sentences, and do not use lists. The platform runs batch and streaming "
    "jobs on Kubernetes, stores tables in object storage, and exposes metrics in Prometheus. "
) * 4


def make_prompts(n: int, kind: str, seed: int = 7) -> list[str]:
    """kind: 'short' (independent questions) or 'shared-prefix' (long common system text)."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        q = f"Explain {rng.choice(TOPICS)}."
        out.append(SHARED_PREFIX + q if kind == "shared-prefix" else q)
    return out
