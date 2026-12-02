"""Tests for exercise 4-2. Do not edit; make them pass by editing my_errors.py.

Run:   uv run pytest exercises/resilience/test_my_errors.py -q
"""

import anthropic
import httpx

from exercises.resilience.my_errors import classify_upstream_error, parse_retry_after

REQUEST = httpx.Request("POST", "https://api.anthropic.com/v1/messages")


def status_error(code: int, retry_after: str | None = None) -> anthropic.APIStatusError:
    """What the SDK raises when Anthropic answers with an error status."""
    headers = {"retry-after": retry_after} if retry_after is not None else {}
    response = httpx.Response(code, request=REQUEST, headers=headers)
    return anthropic.APIStatusError(f"status {code}", response=response, body=None)


# ---- Part 1: parse_retry_after ----


def test_1_missing_or_garbage_gives_default():
    assert parse_retry_after(None) == 10
    assert parse_retry_after("") == 10
    assert parse_retry_after("soon") == 10
    assert parse_retry_after(None, default=4) == 4


def test_2_whole_seconds():
    assert parse_retry_after("7") == 7


def test_3_fractions_round_up():
    assert parse_retry_after("2.5") == 3
    assert parse_retry_after("0.1") == 1


def test_4_clamped_between_1_and_60():
    assert parse_retry_after("0") == 1
    assert parse_retry_after("-3") == 10  # negative is garbage, not "0"
    assert parse_retry_after("600") == 60


# ---- Part 2: classify_upstream_error ----


def test_5_timeout_is_503():
    assert classify_upstream_error(anthropic.APITimeoutError(request=REQUEST)) == (503, 5)


def test_6_connection_error_is_503():
    exc = anthropic.APIConnectionError(request=REQUEST)
    assert classify_upstream_error(exc) == (503, 5)


def test_7_rate_limit_uses_the_servers_retry_after():
    assert classify_upstream_error(status_error(429, retry_after="7")) == (503, 7)
    assert classify_upstream_error(status_error(429)) == (503, 10)


def test_8_provider_down_or_overloaded_is_503():
    for code in (500, 502, 503, 504, 529):
        assert classify_upstream_error(status_error(code)) == (503, 10), code
    assert classify_upstream_error(status_error(529, retry_after="3")) == (503, 3)


def test_9_our_mistakes_stay_500():
    # A bad request or a bad key will fail again on retry: that is a bug / config error.
    for code in (400, 401, 403, 404, 413, 422):
        assert classify_upstream_error(status_error(code)) == (500, None), code


def test_10_anything_else_is_500():
    assert classify_upstream_error(KeyError("answer")) == (500, None)
    assert classify_upstream_error(ValueError("boom")) == (500, None)
