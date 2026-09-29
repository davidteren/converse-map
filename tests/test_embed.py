import math
import urllib.error

import pytest

from codegrasp import CodegraspError, embed
from conftest import NetworkBlocked, failing, http_error

TEXTS = ["def total\n  lines.sum(&:amount)\nend", "class Invoice\nend", "# Guide\n\nSetup steps"]


def unit(vector):
    norm = math.sqrt(math.sumprod(vector, vector))
    return [x / norm for x in vector]


def test_documents_go_in_one_request_with_the_prefix_and_come_back_in_input_order(fake_openrouter):
    fake_openrouter.on[1] = lambda reply: {**reply, "data": reply["data"][::-1]}  # listed out of order
    result = embed.Client().documents(TEXTS)
    [body] = fake_openrouter.requests
    assert body["model"] == "voyageai/voyage-code-4" and "input_type" not in body
    assert body["input"] == [embed.DOCUMENT_PREFIX + text for text in TEXTS]
    assert body["provider"] == {"data_collection": "deny"}
    assert result.vectors == [unit(fake_openrouter.vector(text)) for text in TEXTS]
    assert fake_openrouter.timeouts == [embed.INDEX_TIMEOUT]


def test_a_question_goes_with_the_query_prefix(fake_openrouter):
    vector = embed.Client(embed.SEARCH_ATTEMPTS, embed.SEARCH_TIMEOUT).query("where is the total")
    [body] = fake_openrouter.requests
    assert body["input"] == [embed.QUERY_PREFIX + "where is the total"] and "input_type" not in body
    assert vector == unit(fake_openrouter.vector("where is the total"))
    assert fake_openrouter.timeouts == [embed.SEARCH_TIMEOUT]


def test_every_request_goes_to_the_embeddings_url(fake_openrouter):
    client = embed.Client()
    client.documents(["a"] * 70)
    client.query("b")
    assert fake_openrouter.urls == ["https://openrouter.ai/api/v1/embeddings"] * 3


def test_150_texts_make_three_requests(fake_openrouter):
    result = embed.Client().documents([f"text {n}" for n in range(150)])
    assert [len(body["input"]) for body in fake_openrouter.requests] == [64, 64, 22]
    assert len(result.vectors) == 150


def test_tokens_and_cost_add_up_and_one_missing_makes_that_total_unknown(fake_openrouter):
    texts = [f"text {n}" for n in range(150)]
    whole = embed.Client().documents(texts)
    assert whole.tokens == 1500 and whole.cost == pytest.approx(150e-6)
    fake_openrouter.on[5] = lambda reply: {**reply, "usage": {"total_tokens": 640}}  # no cost
    no_cost = embed.Client().documents(texts)
    assert no_cost.cost is None and no_cost.tokens == 1500
    fake_openrouter.on[8] = lambda reply: {key: value for key, value in reply.items() if key != "usage"}
    no_usage = embed.Client().documents(texts)
    assert no_usage.tokens is None and no_usage.cost is None


def test_a_rate_limit_waits_for_retry_after_then_succeeds(fake_openrouter):
    fake_openrouter.on[1] = failing(lambda: http_error(429, "slow down", retry_after="2"))
    embed.Client().documents(["a"])
    assert len(fake_openrouter.requests) == 2 and fake_openrouter.sleeps == [2]


@pytest.mark.parametrize(("header", "wait"), [("120", 30), ("Wed, 21 Oct 2026 07:28:00 GMT", 1)])
def test_retry_after_is_capped_and_a_date_falls_back_to_the_backoff(fake_openrouter, header, wait):
    fake_openrouter.on[1] = failing(lambda: http_error(429, retry_after=header))
    embed.Client().documents(["a"])
    assert fake_openrouter.sleeps == [wait]


def test_a_503_on_every_attempt_fails_after_five_requests(fake_openrouter):
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    with pytest.raises(embed.CallFailed) as failed:
        embed.Client().documents(["a"])
    assert len(fake_openrouter.requests) == 5 and fake_openrouter.sleeps == [1, 2, 4, 8]
    assert failed.value.message == "HTTP 503 from OpenRouter after 5 attempts (No instances available)"
    assert failed.value.exit_code == 1


def test_a_timeout_is_retried_and_a_timeout_on_every_attempt_says_so(fake_openrouter):
    fake_openrouter.on[1] = fake_openrouter.on[2] = failing(TimeoutError)
    embed.Client().documents(["a"])
    assert len(fake_openrouter.requests) == 3
    fake_openrouter.every = failing(lambda: urllib.error.URLError(TimeoutError("timed out")))
    with pytest.raises(embed.TimedOut) as timed_out:
        embed.Client().documents(["a"])
    assert timed_out.value.seconds == 60 and "within 60 seconds, after 5 attempts" in timed_out.value.message


def test_an_unreachable_host_fails_with_the_cause(fake_openrouter):
    fake_openrouter.every = failing(lambda: urllib.error.URLError(ConnectionRefusedError(61, "Connection refused")))
    with pytest.raises(embed.CallFailed, match="could not reach openrouter.ai after 5 attempts"):
        embed.Client().documents(["a"])


def test_a_short_answer_is_retried_then_names_the_count(fake_openrouter):
    fake_openrouter.every = lambda reply: {**reply, "data": reply["data"][:2]}
    with pytest.raises(embed.CallFailed, match="a response with 2 vectors for 3 texts after 5 attempts"):
        embed.Client().documents(["a", "b", "c"])
    assert len(fake_openrouter.requests) == 5


def test_a_rejected_key_stops_at_once(fake_openrouter):
    fake_openrouter.every = failing(lambda: http_error(401, "User not found"))
    with pytest.raises(embed.KeyRejected) as rejected:
        embed.Client().documents(["a"])
    assert len(fake_openrouter.requests) == 1 and rejected.value.exit_code == 2
    assert rejected.value.message == "OpenRouter rejected the key: HTTP 401 (User not found); check OPENROUTER_API_KEY"


def test_no_credits_stops_at_once_and_says_so(fake_openrouter):
    fake_openrouter.every = failing(lambda: http_error(402, "Insufficient credits"))
    with pytest.raises(embed.CallFailed, match="the account has no credits"):
        embed.Client().documents(["a"])
    assert len(fake_openrouter.requests) == 1


def test_a_bad_request_stops_at_once(fake_openrouter):
    fake_openrouter.every = failing(lambda: http_error(400, "bad input"))
    with pytest.raises(embed.CallFailed, match=r"HTTP 400 from OpenRouter \(bad input\)"):
        embed.Client().documents(["a"])
    assert len(fake_openrouter.requests) == 1


def test_vectors_of_different_lengths_fail(fake_openrouter):
    def shorter(reply):
        reply["data"][1]["embedding"] = reply["data"][1]["embedding"][:10]
        return reply

    fake_openrouter.every = shorter
    with pytest.raises(embed.CallFailed, match="vectors of different lengths"):
        embed.Client().documents(["a", "b"])


@pytest.mark.parametrize("indexes", [[0, 0], [0, 2]])
def test_a_repeated_or_missing_index_fails(fake_openrouter, indexes):
    def reindex(reply):
        for item, index in zip(reply["data"], indexes):
            item["index"] = index
        return reply

    fake_openrouter.every = reindex
    with pytest.raises(embed.CallFailed, match="index values are not 0 to 1"):
        embed.Client().documents(["a", "b"])


def test_the_key_never_appears_in_a_message(fake_openrouter, monkeypatch, caplog):
    sentinel = "sk-or-sentinel-0123456789"
    monkeypatch.setenv(embed.KEY, sentinel)
    for status in (401, 400, 503):
        fake_openrouter.every = failing(lambda: http_error(status, f"no such key {sentinel}"))
        with pytest.raises(CodegraspError) as error:
            embed.Client().documents(["a"])
        assert sentinel not in error.value.message and "[redacted]" in error.value.message
    assert sentinel not in caplog.text


def test_no_key_is_bad_setup_with_the_shared_wording():
    with pytest.raises(CodegraspError) as error:
        embed.Client()
    assert error.value.exit_code == 2 and error.value.message == embed.NO_KEY


def test_without_the_fake_the_call_meets_the_network_guard(monkeypatch):
    monkeypatch.setenv(embed.KEY, "dummy")
    monkeypatch.setattr(embed, "sleep", lambda seconds: None)
    with pytest.raises(NetworkBlocked):  # the client goes through the one call that tests replace
        embed.Client().documents(["a"])
