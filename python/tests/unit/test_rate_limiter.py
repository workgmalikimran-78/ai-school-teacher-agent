from app.quality.guardrails.rate_limiter import InMemoryRateLimiter


def test_allows_requests_under_the_limit():
    limiter = InMemoryRateLimiter(max_requests=3, window_seconds=60)

    assert limiter.is_allowed("client-a") is True
    assert limiter.is_allowed("client-a") is True
    assert limiter.is_allowed("client-a") is True


def test_blocks_requests_over_the_limit_within_the_window():
    limiter = InMemoryRateLimiter(max_requests=2, window_seconds=60)

    assert limiter.is_allowed("client-a") is True
    assert limiter.is_allowed("client-a") is True
    assert limiter.is_allowed("client-a") is False


def test_limits_are_tracked_independently_per_key():
    limiter = InMemoryRateLimiter(max_requests=1, window_seconds=60)

    assert limiter.is_allowed("client-a") is True
    assert limiter.is_allowed("client-b") is True
    assert limiter.is_allowed("client-a") is False


def test_window_resets_after_time_passes(monkeypatch):
    current_time = [1000.0]
    monkeypatch.setattr("app.quality.guardrails.rate_limiter.time.monotonic", lambda: current_time[0])

    limiter = InMemoryRateLimiter(max_requests=1, window_seconds=10)
    assert limiter.is_allowed("client-a") is True
    assert limiter.is_allowed("client-a") is False

    current_time[0] += 11
    assert limiter.is_allowed("client-a") is True
