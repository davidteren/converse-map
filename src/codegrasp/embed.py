"""The OpenRouter embedding client: texts in, unit-length vectors out.

One JSON POST per request, with the standard library. The key comes from OPENROUTER_API_KEY
only, and no message ever carries its value. Tests replace `urlopen`, the one network call.
"""

import http.client
import json
import math
import os
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from time import sleep

from codegrasp import CodegraspError

URL = "https://openrouter.ai/api/v1/embeddings"
MODEL = "voyageai/voyage-code-4"
KEY = "OPENROUTER_API_KEY"
# One message for a person at a terminal and for an agent's server. Both paths keep the key in the
# environment: a client's settings file stores it as plain text (AGENTS.md rule 5).
NO_KEY = (
    f"{KEY} is not set in the environment that started CodeGrasp; export it in your shell and run the command "
    "again, or export it in the shell that starts the agent and restart the agent"
)
BAD_KEY = (
    f"{KEY} holds a space, a line break, or another character that a request header cannot carry; "
    "set it again without it"
)
# Voyage documents its `input_type` flag as these fixed prefixes. The client adds them itself and
# never sends the flag: the live check found the same vectors either way (cosine 0.99997 or more).
DOCUMENT_PREFIX = "Represent the document for retrieval: "
QUERY_PREFIX = "Represent the query for retrieving supporting documents: "
# The live check found that OpenRouter routes this model with no data collection,
# so every request asks for a provider that does not keep its inputs.
PROVIDER = {"data_collection": "deny"}

BATCH = 64  # texts per request; Voyage allows 1,000 texts and 320,000 tokens
# Characters of text per request, not counting DOCUMENT_PREFIX (38 more per text). 64 chunks of 6,000 characters of dense text, such as Japanese Markdown
# or base64, could pass 320,000 tokens, and the same request would then fail on every run.
# 150,000 characters stay under the cap even at 2 tokens per character.
BATCH_CHARS = 150_000
INDEX_ATTEMPTS, INDEX_TIMEOUT = 5, 60  # a first build must survive a short rate limit
SEARCH_ATTEMPTS, SEARCH_TIMEOUT, SEARCH_WAIT = 2, 15, 1  # an agent is waiting for the answer
MAX_WAIT = 30  # seconds: the default cap on each wait between attempts
RETRIED = frozenset({408, 429, 500, 502, 503, 504})

urlopen = urllib.request.urlopen  # the one network call; tests replace it


class KeyRejected(CodegraspError):
    """The key cannot be used: OpenRouter refused it (HTTP 401 or 403), or no header can carry it. Exit 2."""

    def __init__(self, message: str, report: dict | None = None):
        super().__init__(message, exit_code=2, report=report)


class TimedOut(CodegraspError):
    """No answer within the timeout, on every attempt."""

    def __init__(self, message: str, seconds: int):
        super().__init__(message, exit_code=1)
        self.seconds = seconds


class CallFailed(CodegraspError):
    """Any other failure: at once for an answer that cannot change, else after every attempt."""

    def __init__(self, message: str):
        super().__init__(message, exit_code=1)


@dataclass(frozen=True)
class Embedded:
    vectors: list[list[float]]  # unit length, in input order
    tokens: int | None  # None when a response did not report its tokens
    cost: float | None  # None when a response did not report its cost


def add_known(total: float | None, part: float | None) -> float | None:
    """A running total the API may not report: one unknown part makes the total unknown, never zero."""
    return None if total is None or part is None else total + part


class _Retry(Exception):
    """One attempt failed in a way that another attempt may fix."""

    def __init__(self, cause: str, said: str = "", wait: float | None = None, timed_out: bool = False):
        super().__init__(cause)
        self.cause, self.said, self.wait, self.timed_out = cause, said, wait, timed_out


class BadReply(_Retry):
    """A reply of the wrong shape. The client retries it like an HTTP 502; the live check reports it."""


class Client:
    """Embeds texts through OpenRouter. Build it only to make a call: it needs the key."""

    def __init__(self, attempts: int = INDEX_ATTEMPTS, timeout: int = INDEX_TIMEOUT, max_wait: int = MAX_WAIT):
        key = os.environ.get(KEY)
        if not key:
            raise CodegraspError(NO_KEY)
        if not header_safe(key):  # http.client would put the key in the text of its error
            raise KeyRejected(BAD_KEY)
        self._key, self.attempts, self.timeout, self.max_wait = key, attempts, timeout, max_wait

    def documents(self, texts: Sequence[str]) -> Embedded:
        """Vectors for chunk texts, in input order, in the requests that `batches` makes."""
        vectors: list[list[float]] = []
        tokens: int | None = 0
        cost: float | None = 0.0
        for batch in batches(texts):
            part = self._embed([DOCUMENT_PREFIX + text for text in batch])
            vectors += part.vectors
            tokens, cost = add_known(tokens, part.tokens), add_known(cost, part.cost)
        return Embedded(vectors, tokens, cost)

    def query(self, question: str) -> list[float]:
        """The vector for one question."""
        return self._embed([QUERY_PREFIX + question]).vectors[0]

    def _embed(self, inputs: list[str]) -> Embedded:
        body = json.dumps({"model": MODEL, "input": inputs, "provider": PROVIDER}).encode()
        for attempt in range(1, self.attempts + 1):
            try:
                return parse_reply(self._post(body, attempt), len(inputs))
            except _Retry as retry:
                last = retry
                if attempt < self.attempts:
                    sleep(min(_backoff(attempt) if retry.wait is None else retry.wait, self.max_wait))
        tries = f"after {self.attempts} attempts"
        if last.timed_out:
            raise TimedOut(f"no answer from OpenRouter within {self.timeout} seconds, {tries}", self.timeout)
        raise CallFailed(self._clean(f"{last.cause} {tries}{_note(last.said)}"))

    def _post(self, body: bytes, attempt: int) -> dict:
        request = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
        request.add_unredirected_header("Authorization", f"Bearer {self._key}")  # never sent on to a redirect
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            status, said = error.code, _api_message(error)
            if status == 401:
                raise KeyRejected(self._clean(f"OpenRouter rejected the key: HTTP 401{_note(said)}; check {KEY}")) from None
            if status == 403:  # by OpenRouter's docs: missing permissions, a guardrail block, or a moderation flag
                raise KeyRejected(
                    self._clean(f"OpenRouter refused the request: HTTP 403{_note(said)}; check {KEY} and the account's settings")
                ) from None
            if status in RETRIED:
                wait = _retry_after(error.headers.get("Retry-After"), attempt)
                raise _Retry(f"HTTP {status} from OpenRouter", said, wait) from None
            if status == 402:
                raise CallFailed(self._clean(f"HTTP 402 from OpenRouter: the account has no credits{_note(said)}")) from None
            raise CallFailed(self._clean(f"HTTP {status} from OpenRouter{_note(said)}")) from None
        except TimeoutError:
            raise _Retry("no answer", timed_out=True) from None
        except urllib.error.URLError as error:
            if isinstance(error.reason, TimeoutError):
                raise _Retry("no answer", timed_out=True) from None
            raise _Retry("could not reach openrouter.ai", str(error.reason)) from None
        except OSError as error:  # refused, dropped, or a TLS failure after the request went out
            raise _Retry("could not reach openrouter.ai", str(error)) from None
        except (ValueError, http.client.HTTPException):  # a body that is not JSON, or a cut-off one
            raise _Retry("a broken response from OpenRouter") from None

    def _clean(self, text: str) -> str:
        return text.replace(self._key, "[redacted]")


def header_safe(key: str) -> bool:
    """True when an HTTP header can carry the key as it is: printable ASCII, with no space at either end."""
    return key.isascii() and key.isprintable() and key == key.strip()


def _api_message(error: urllib.error.HTTPError) -> str:
    """OpenRouter's own error message, or an empty string."""
    try:
        message = json.load(error)["error"]["message"]
    except (ValueError, KeyError, TypeError, OSError, http.client.HTTPException):
        return ""
    return message if isinstance(message, str) else ""


def _note(said: str) -> str:
    return f" ({said})" if said else ""


def _backoff(attempt: int) -> int:
    return 2 ** (attempt - 1)  # 1, 2, 4, 8 seconds; the client caps each wait


def _retry_after(header: str | None, attempt: int) -> int:
    """Seconds from a whole-number `Retry-After`, or the backoff for any other form. The client caps each wait."""
    value = (header or "").strip()
    if value.isascii() and value.isdigit():  # `str.isdigit` also accepts "²"
        return int(value) if len(value) <= 6 else MAX_WAIT  # `int` refuses a string of over 4,300 digits
    return _backoff(attempt)


def parse_reply(reply: dict, count: int) -> Embedded:
    """Vectors in input order. A reply of the wrong shape is retried like an HTTP 502.

    The live check reuses it, so a reply that it accepts is one that indexing accepts.
    """
    data = reply.get("data") if isinstance(reply, dict) else None
    if not isinstance(data, list) or len(data) != count:
        found = len(data) if isinstance(data, list) else "no"
        raise BadReply(f"a response with {found} vectors for {count} texts")
    indexes = [item.get("index") if isinstance(item, dict) else None for item in data]
    if not all(_whole(index) for index in indexes) or sorted(indexes) != list(range(count)):
        raise BadReply(f"a response whose index values are not 0 to {count - 1}")
    vectors = [item.get("embedding") for item in sorted(data, key=lambda item: item["index"])]
    if not all(isinstance(vector, list) and vector and all(_number(x) for x in vector) for vector in vectors):
        raise BadReply("a response with a vector that is not a list of numbers")
    if len({len(vector) for vector in vectors}) != 1:
        raise BadReply("a response with vectors of different lengths")
    units = [_unit(vector) for vector in vectors]
    usage = reply.get("usage")
    usage = usage if isinstance(usage, dict) else {}
    tokens, cost = usage.get("total_tokens"), usage.get("cost")
    return Embedded(units, tokens if _whole(tokens) else None, cost if _number(cost) else None)


def _whole(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _number(value: object) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # an int too large for a float
        return False


def batches[T](items: Iterable[T], text: Callable[[T], str] = str) -> Iterator[list[T]]:
    """The items in order, in requests of at most BATCH texts and BATCH_CHARS characters of text.

    One text longer than BATCH_CHARS goes in a request by itself. The prefix the client adds is not counted.
    """
    batch: list[T] = []
    chars = 0
    for item in items:
        size = len(text(item))
        if batch and (len(batch) == BATCH or chars + size > BATCH_CHARS):
            yield batch
            batch, chars = [], 0
        batch.append(item)
        chars += size
    if batch:
        yield batch


def _unit(vector: list[float]) -> list[float]:
    norm = math.hypot(*vector)  # scales as it goes, so no square overflows
    if not math.isfinite(norm):  # dividing by it would give zeros
        raise BadReply("a response with a vector whose norm is not finite")
    if norm == 0:
        raise BadReply("a response with a zero vector")
    unit = [x / norm for x in vector]
    if not math.isclose(math.hypot(*unit), 1):  # a norm so small that it rounded, such as 5e-324
        raise BadReply("a response with a vector too small to scale to length 1")
    return unit
