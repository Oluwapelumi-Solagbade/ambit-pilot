#!/usr/bin/env python3
"""
How much free-tier quota is left, and when does it come back?

Groq's documentation defines the requests-per-day limit but does not say when
the counter resets, so guessing wastes a day either way: wait too long and you
lose hours, start too early and the run dies at call three. The API reports it
in response headers. This asks.

Costs one request per model, which counts against the same quota, so run it
once rather than in a loop.

Usage:
    export OPENAI_BASE_URL=https://api.groq.com/openai/v1
    export OPENAI_API_KEY=...
    python check_quota.py
    python check_quota.py --models openai/gpt-oss-120b qwen/qwen3.8-27b
"""

import argparse
import os
import sys

DEFAULT_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]

INTERESTING = [
    ("x-ratelimit-limit-requests", "requests allowed per day"),
    ("x-ratelimit-remaining-requests", "requests left today"),
    ("x-ratelimit-reset-requests", "until the request counter resets"),
    ("x-ratelimit-remaining-tokens", "tokens left this minute"),
    ("retry-after", "seconds to wait (only sent on a 429)"),
]


def probe(client, model):
    """One minimal call. Returns (headers, error_text)."""
    try:
        raw = client.chat.completions.with_raw_response.create(
            model=model,
            max_tokens=1,
            messages=[{"role": "user", "content": "hi"}],
        )
        return dict(raw.headers), ""
    except Exception as e:                                       # noqa: BLE001
        # A 429 still carries the headers, and they are the ones we most want.
        headers = {}
        resp = getattr(e, "response", None)
        if resp is not None and getattr(resp, "headers", None) is not None:
            headers = dict(resp.headers)
        return headers, f"{type(e).__name__}: {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    args = ap.parse_args()

    if not os.environ.get("OPENAI_API_KEY"):
        print("OPENAI_API_KEY is not set", file=sys.stderr)
        return 1
    base = os.environ.get("OPENAI_BASE_URL", "(default OpenAI endpoint)")
    print(f"endpoint: {base}\n")

    from openai import OpenAI
    client = OpenAI()

    ready = []
    for model in args.models:
        headers, err = probe(client, model)
        print(f"--- {model}")
        if err:
            print(f"    error: {err[:160]}")
        if not headers:
            print("    no rate-limit headers returned")
            print()
            continue
        for key, meaning in INTERESTING:
            if key in headers:
                print(f"    {headers[key]:>12}   {meaning}")
        left = headers.get("x-ratelimit-remaining-requests")
        try:
            if left is not None and int(float(left)) > 0:
                ready.append((model, int(float(left))))
        except ValueError:
            pass
        print()

    if ready:
        print("Ready to run now:")
        for model, n in ready:
            print(f"  {model}: about {n} requests available")
        usable = min(n for _, n in ready)
        print(f"\nA full pass needs 90 requests per model "
              f"(30 items x 3 prompt strengths x 1 repeat).")
        if usable >= 90:
            print("Enough for a full pass.")
        else:
            print(f"Not enough for a full pass on every model. Either wait for the "
                  f"reset above, or run now with --max-calls and finish with "
                  f"--resume once the quota comes back. Nothing is lost either way.")
    else:
        print("No model has requests left. The reset figure above says how long.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
