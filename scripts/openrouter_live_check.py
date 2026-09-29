"""A manual live check of the OpenRouter embeddings call (EP-04, F-9). It is never part of the test suite.

It sends only the fixed, made-up text below, never a repo's code, and costs well under one cent.
Run it once before the embedding client changes, and again whenever the pinned model changes:

    uv run python scripts/openrouter_live_check.py

It reports the vector length, the response fields, how Voyage's documented prefix compares with
the `input_type` flag, and whether OpenRouter can route this model with no data collection. It
exits 0 only when the prefixed call and the no-collection call both work, because every request
that CodeGrasp sends is prefixed and asks for no collection.
"""

import json
import math
import os
import sys
import urllib.error
import urllib.request

from codegrasp.embed import BAD_KEY, DOCUMENT_PREFIX, MODEL, PROVIDER, QUERY_PREFIX, URL, header_safe

METHOD = "def total\n  line_items.sum(&:amount_cents)\nend\n"
QUESTION = "where is the invoice total computed"


def call(key: str, body: dict) -> tuple[int, dict]:
    """POST one embeddings request. Returns the HTTP status and the parsed body ({} when unreadable)."""
    request = urllib.request.Request(
        URL,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.load(error)
        except ValueError:
            return error.code, {}


def vectors(reply: dict) -> list[list[float]]:
    return [item["embedding"] for item in sorted(reply["data"], key=lambda item: item["index"])]


def cosine(one: list[float], other: list[float]) -> float:
    dot = sum(a * b for a, b in zip(one, other))
    return dot / (math.sqrt(sum(a * a for a in one)) * math.sqrt(sum(b * b for b in other)))


def main() -> int:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        print("OPENROUTER_API_KEY is not set; set it in this shell, then run the check again", file=sys.stderr)
        return 2
    if not header_safe(key):  # http.client would print the key in its error
        print(BAD_KEY, file=sys.stderr)
        return 2

    def problem(status: int, reply: dict) -> str:
        message = (reply.get("error") or {}).get("message", "no message")
        return f"HTTP {status}: {message}".replace(key, "[redacted]")

    print(f"model: {MODEL}")
    status, prefixed = call(key, {"model": MODEL, "input": [DOCUMENT_PREFIX + METHOD, QUERY_PREFIX + QUESTION]})
    if status != 200:
        print(f"1. prefixed texts: {problem(status, prefixed)}")
        return 1
    document, query = vectors(prefixed)
    usage = prefixed.get("usage")
    print(f"1. prefixed texts, no flag: HTTP 200, {len(prefixed['data'])} vectors of length {len(document)}")
    print(f"   response fields: {', '.join(sorted(prefixed))}")
    print(f"   usage: {json.dumps(usage) if usage is not None else 'absent'}")
    print(f"   cost at the top level: {prefixed['cost'] if 'cost' in prefixed else 'absent'}")

    flagged = {}
    for name, text, kind in (("document", METHOD, "document"), ("query", QUESTION, "query")):
        status, reply = call(key, {"model": MODEL, "input": [text], "input_type": kind})
        flagged[name] = vectors(reply)[0] if status == 200 else None
        print(f"2. {name} with input_type={kind!r}: " + ("HTTP 200" if status == 200 else problem(status, reply)))
    for name, own in (("document", document), ("query", query)):
        twin = flagged[name]
        print(f"   cosine, prefixed vs flagged {name}: " + (f"{cosine(own, twin):.6f}" if twin else "not available"))

    status, reply = call(key, {"model": MODEL, "input": [DOCUMENT_PREFIX + METHOD], "provider": PROVIDER})
    if status != 200:
        print(f"3. no-collection routing (provider.data_collection=deny): refused, {problem(status, reply)}")
        return 1
    same = cosine(vectors(reply)[0], document)
    print(f"3. no-collection routing (provider.data_collection=deny): works, HTTP 200, cosine to call 1: {same:.6f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
