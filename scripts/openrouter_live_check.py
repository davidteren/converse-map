"""A manual live check of the OpenRouter embeddings call (EP-04, F-9). It is never part of the test suite.

It sends only the fixed, made-up text below, never a repo's code, and costs well under one cent.
Run it once before the embedding client changes, and again whenever the pinned model changes:

    uv run python scripts/openrouter_live_check.py

It reports the vector length, the response fields, how Voyage's documented prefix compares with
the `input_type` flag, and whether OpenRouter can route this model with no data collection. It
exits 0 only when the prefixed call and the no-collection call both work, because every request
that conv-map sends is prefixed and asks for no collection.
"""

import http.client
import json
import math
import os
import sys
import urllib.error
import urllib.request

from converse_map.embed import BAD_KEY, DOCUMENT_PREFIX, MODEL, PROVIDER, QUERY_PREFIX, URL, BadReply, header_safe, parse_reply

METHOD = "def total\n  line_items.sum(&:amount_cents)\nend\n"
QUESTION = "where is the invoice total computed"


def call(key: str, body: dict) -> tuple[int, dict]:
    """POST one embeddings request. Returns the HTTP status and the reply as a dict.

    Status 0 means no HTTP answer: a refused or dropped connection, or a timeout. A body that
    cannot be read, or is not a JSON object, comes back as an `error` with a message.
    """
    request = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    request.add_unredirected_header("Authorization", f"Bearer {key}")  # never sent on to a redirect
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status = error.code
        try:
            raw = error.read()
        except (OSError, http.client.HTTPException):  # a cut-off error body
            raw = b""
    except (OSError, http.client.HTTPException) as error:
        return 0, {"error": {"message": f"{type(error).__name__}: {error}"}}
    try:
        reply = json.loads(raw)
    except ValueError:
        return status, {"error": {"message": "a body that is not JSON"}}
    return status, reply if isinstance(reply, dict) else {"error": {"message": "a reply that is not a JSON object"}}


def vectors(reply: dict, count: int) -> list[list[float]]:
    """The vectors, after the client's own checks of the reply. A ValueError says why the client refuses it."""
    try:
        return parse_reply(reply, count).vectors
    except BadReply as error:
        raise ValueError(f"a reply that the client refuses: {error}") from None


def cosine(one: list[float], other: list[float]) -> float:
    return math.sumprod(one, other) / math.sqrt(math.sumprod(one, one) * math.sumprod(other, other))


def main() -> int:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        print("OPENROUTER_API_KEY is not set; set it in this shell, then run the check again", file=sys.stderr)
        return 2
    if not header_safe(key):  # http.client would print the key in its error
        print(BAD_KEY, file=sys.stderr)
        return 2

    def problem(status: int, reply: dict) -> str:
        error = reply.get("error")
        message = error.get("message", "no message") if isinstance(error, dict) else (error or "no message")
        return (f"HTTP {status}: {message}" if status else f"no answer: {message}").replace(key, "[redacted]")

    print(f"model: {MODEL}")
    status, prefixed = call(key, {"model": MODEL, "input": [DOCUMENT_PREFIX + METHOD, QUERY_PREFIX + QUESTION]})
    try:
        if status != 200:
            raise ValueError(problem(status, prefixed))
        document, query = vectors(prefixed, 2)
    except ValueError as error:
        print(f"1. prefixed texts: {error}")
        return 1
    usage = prefixed.get("usage")
    print(f"1. prefixed texts, no flag: HTTP 200, {len(prefixed['data'])} vectors of length {len(document)}")
    print(f"   response fields: {', '.join(sorted(prefixed))}")
    print(f"   usage: {json.dumps(usage) if usage is not None else 'absent'}")
    print(f"   cost at the top level: {prefixed['cost'] if 'cost' in prefixed else 'absent'}")

    flagged = {}
    for name, text, kind in (("document", METHOD, "document"), ("query", QUESTION, "query")):
        status, reply = call(key, {"model": MODEL, "input": [text], "input_type": kind})
        try:
            if status != 200:
                raise ValueError(problem(status, reply))
            flagged[name], outcome = vectors(reply, 1)[0], "HTTP 200"
        except ValueError as error:
            flagged[name], outcome = None, str(error)
        print(f"2. {name} with input_type={kind!r}: {outcome}")
    for name, own in (("document", document), ("query", query)):
        twin = flagged[name]
        print(f"   cosine, prefixed vs flagged {name}: " + (f"{cosine(own, twin):.6f}" if twin else "not available"))

    status, reply = call(key, {"model": MODEL, "input": [DOCUMENT_PREFIX + METHOD], "provider": PROVIDER})
    try:
        if status != 200:
            raise ValueError(problem(status, reply))
        [routed] = vectors(reply, 1)
    except ValueError as error:
        print(f"3. no-collection routing (provider.data_collection=deny): refused, {error}")
        return 1
    same = cosine(routed, document)
    print(f"3. no-collection routing (provider.data_collection=deny): works, HTTP 200, cosine to call 1: {same:.6f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
