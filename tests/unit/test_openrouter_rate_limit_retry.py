"""Unit test for _create_with_rate_limit_retry: recovers from OpenRouter's
429 (new-account rate limit) rather than aborting the batch. No real API
calls -- the client's create() is faked.
"""

from unittest.mock import MagicMock

from openai import RateLimitError

from stranded_guest_helper.agents.openrouter_runner import _create_with_rate_limit_retry


def _fake_response(retry_after: str = "0.01") -> MagicMock:
    response = MagicMock()
    response.headers = {"retry-after": retry_after}
    response.request = MagicMock()
    return response


async def test_recovers_after_transient_rate_limit_errors():
    attempts = 0

    async def flaky_create(**kwargs):
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RateLimitError("rate limited", response=_fake_response(), body=None)
        return "success"

    client = MagicMock()
    client.chat.completions.create = flaky_create

    result = await _create_with_rate_limit_retry(client, model="x", messages=[], tools=[])

    assert result == "success"
    assert attempts == 3


async def test_reraises_after_exhausting_retries():
    async def always_rate_limited(**kwargs):
        raise RateLimitError("rate limited", response=_fake_response(), body=None)

    client = MagicMock()
    client.chat.completions.create = always_rate_limited

    try:
        await _create_with_rate_limit_retry(client, model="x", messages=[], tools=[])
    except RateLimitError:
        pass
    else:
        raise AssertionError("expected RateLimitError to propagate after max retries")
