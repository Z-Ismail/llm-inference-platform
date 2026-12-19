from loadgen.prompts import SHARED_PREFIX, make_prompts
from loadgen.stats import Result, percentile, summarise, to_markdown


def test_percentile_interpolates():
    assert percentile([], 50) is None
    assert percentile([3.0], 95) == 3.0
    assert percentile([1.0, 2.0, 3.0, 4.0], 50) == 2.5
    assert percentile([1.0, 2.0, 3.0, 4.0], 100) == 4.0


def test_summarise_counts_and_rates():
    rs = [
        Result(ok=True, ttft_s=0.2, latency_s=1.2, output_tokens=11),
        Result(ok=True, ttft_s=0.4, latency_s=2.4, output_tokens=21),
        Result(ok=False, status=503),
        Result(ok=False, error="ReadTimeout"),
    ]
    s = summarise(rs, duration_s=4.0)
    assert (s.requests, s.succeeded, s.failed) == (4, 2, 2)
    assert s.output_tokens == 32 and s.output_tokens_per_s == 8.0
    assert s.tpot_p50_s == 0.1
    assert s.errors == {"HTTP 503": 1, "ReadTimeout": 1}
    assert "| Output tokens / s | 8.0 |" in to_markdown(s, "t")


def test_prompts_are_deterministic():
    assert make_prompts(5, "short") == make_prompts(5, "short")
    assert all(p.startswith(SHARED_PREFIX) for p in make_prompts(3, "shared-prefix"))
