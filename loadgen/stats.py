"""Summary statistics for a load run."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Result:
    ok: bool
    ttft_s: float | None = None
    latency_s: float | None = None
    prompt_tokens: int = 0
    output_tokens: int = 0
    status: int | None = None
    error: str | None = None


def percentile(values: list[float], q: float) -> float | None:
    """Linear-interpolated percentile, q in [0, 100]."""
    if not values:
        return None
    xs = sorted(values)
    if len(xs) == 1:
        return xs[0]
    pos = (len(xs) - 1) * q / 100
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


@dataclass
class Summary:
    requests: int
    succeeded: int
    failed: int
    duration_s: float
    ttft_p50_s: float | None
    ttft_p95_s: float | None
    latency_p50_s: float | None
    latency_p95_s: float | None
    output_tokens: int
    output_tokens_per_s: float
    tpot_p50_s: float | None
    errors: dict[str, int] = field(default_factory=dict)


def summarise(results: list[Result], duration_s: float) -> Summary:
    ok = [r for r in results if r.ok]
    ttft = [r.ttft_s for r in ok if r.ttft_s is not None]
    lat = [r.latency_s for r in ok if r.latency_s is not None]
    tpot = [
        (r.latency_s - r.ttft_s) / (r.output_tokens - 1)
        for r in ok
        if r.latency_s is not None and r.ttft_s is not None and r.output_tokens > 1
    ]
    errors: dict[str, int] = {}
    for r in results:
        if not r.ok:
            key = r.error or f"HTTP {r.status}"
            errors[key] = errors.get(key, 0) + 1
    out_tokens = sum(r.output_tokens for r in ok)
    return Summary(
        requests=len(results),
        succeeded=len(ok),
        failed=len(results) - len(ok),
        duration_s=duration_s,
        ttft_p50_s=percentile(ttft, 50),
        ttft_p95_s=percentile(ttft, 95),
        latency_p50_s=percentile(lat, 50),
        latency_p95_s=percentile(lat, 95),
        output_tokens=out_tokens,
        output_tokens_per_s=out_tokens / duration_s if duration_s > 0 else 0.0,
        tpot_p50_s=percentile(tpot, 50),
        errors=errors,
    )


def to_markdown(s: Summary, title: str) -> str:
    def f(v: float | None, unit: str = "s") -> str:
        return "n/a" if v is None else f"{v:.3f} {unit}"

    rows = [
        ("Requests (ok / failed)", f"{s.succeeded} / {s.failed}"),
        ("Duration", f(s.duration_s)),
        ("TTFT p50 / p95", f"{f(s.ttft_p50_s)} / {f(s.ttft_p95_s)}"),
        ("Latency p50 / p95", f"{f(s.latency_p50_s)} / {f(s.latency_p95_s)}"),
        ("Time per output token p50", f(s.tpot_p50_s)),
        ("Output tokens", str(s.output_tokens)),
        ("Output tokens / s", f"{s.output_tokens_per_s:.1f}"),
    ]
    lines = [f"### {title}", "", "| Metric | Value |", "| --- | --- |"]
    lines += [f"| {k} | {v} |" for k, v in rows]
    if s.errors:
        lines += ["", "Errors: " + ", ".join(f"{k} x{v}" for k, v in s.errors.items())]
    return "\n".join(lines) + "\n"
