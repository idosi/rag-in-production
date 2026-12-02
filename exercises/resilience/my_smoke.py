"""EXERCISE 4-4: one REAL question before a new version gets any traffic.

Run the tests:   uv run pytest exercises/resilience/test_my_smoke.py -q
They all fail now. Make them pass one by one, and commit after each green test.

WHY
    The CD pipeline (step 3f) deploys every new version as a "candidate" revision with NO
    traffic, runs scripts/smoke.sh against it, and only then moves the traffic. But in CD
    smoke.sh runs WITHOUT an API key, so it only checks /health, /ready and "401 without a
    key". A version where Claude is broken (wrong model name, the secret with the key not
    mounted, a prompt change that makes every answer "I couldn't find this") passes all three.

    So we add ONE real question, about $0.008 per deploy. If its answer is not good enough,
    the step fails, the traffic never moves, and users keep getting the old revision.
    That is a free rollback: the broken version never served anyone.

    You write the JUDGE: a pure function that looks at the HTTP status and the JSON body and
    lists what is wrong. Pure = no network, so it is easy to test. The small part that sends
    the request (send_question, below) is given; it uses only the standard library, so the
    CD runner can run it with plain `python3`, no install.

THE /ask RESPONSE (see AskResponse in src/rag/api.py)
    {"answer": "Use `q: str | None = None` ... [1]",
     "citations": [{"id": 1, "heading": "...", "url": "https://fastapi.tiangolo.com/...",
                    "score": 0.83, "cited": true}, ...],
     "usage": {"model": "...", "input_tokens": 900, "output_tokens": 120,
               "cache_hit": false, "cost_usd": 0.0081}}

PART 1 (tests 1-6):  judge_answer(status, body, max_cost_usd=0.05) -> list[str]
    Return a list of problems, one short English sentence each. [] = passed.
    Check, in this order (and keep collecting: report ALL problems, not just the first),
    EXCEPT rule 1, which returns at once because there is no body to look at:
      1. status is not 200                     -> ["expected status 200, got 503"]   (stop here)
      2. answer is empty or only spaces        -> "empty answer"
      3. answer is NOT_FOUND or REFUSAL (below) -> "no real answer: ..." (any text after it)
      4. no citation with "cited": true        -> "no cited source"
      5. usage.cache_hit is true    -> "answer came from the cache, Claude was not called"
      6. usage.cost_usd missing, or > max      -> "cost ..." (any text after it)
    Use body.get(...) with defaults: a missing key is a problem to report, not a KeyError.

PART 2 (tests 7-8):  main(argv, send=send_question) -> int     (the exit code)
    argv = [url]. Reads the key from the environment variable SMOKE_API_KEY.
      - no key        -> print "SMOKE_API_KEY is not set" and return 2 (config error, not a bad
                         version; do not spend money guessing)
      - otherwise     -> status, body = send(url, key, QUESTION)
                         problems = judge_answer(status, body)
                         print each problem as "FAIL: <problem>" and return 1, or
                         print "OK: ..." (anything) and return 0

HINTS (open one at a time, only when stuck)
    1. Part 1: problems = [] at the top, append as you go, return at the end.
    2. Rule 4: any(c.get("cited") for c in body.get("citations", [])).
    3. Part 2: os.environ.get("SMOKE_API_KEY"). The tests use monkeypatch to set or remove it.

THINK ABOUT (we discuss after the tests are green)
    - Rule 5: the candidate revision is a NEW container, so its in-memory cache is empty.
      If the answer still came from a cache, what would that mean? Why is a cache hit a FAIL
      for a smoke test, while it is a success in production?
    - Why one question and not the 30 questions of the golden set? (Cost, time, flakiness.
      Where do the 30 questions belong instead?)
    - The smoke question costs money and counts toward DAILY_BUDGET_USD. What happens to
      deploys if the budget is already spent today? Is that what you want?
    - LLM answers vary. Which of the rules above could fail on a GOOD version by bad luck?
"""

import json
import os  # noqa: F401  (you will need it)
import urllib.error
import urllib.request

NOT_FOUND = "I couldn't find this in the FastAPI docs I have."  # same as rag.generator
REFUSAL = "The model declined to answer this question."  # same as rag.generator
QUESTION = "How do I make a query parameter optional?"


def judge_answer(status: int, body: dict, max_cost_usd: float = 0.05) -> list[str]:
    raise NotImplementedError  # PART 1


def send_question(url: str, api_key: str, question: str) -> tuple[int, dict]:
    """POST {url}/ask with the key. Returns (status, json_body). GIVEN, do not change."""
    request = urllib.request.Request(
        f"{url.rstrip('/')}/ask",
        data=json.dumps({"question": question}).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=70) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as e:  # 4xx / 5xx still have a status and maybe a body
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


def main(argv: list[str], send=send_question) -> int:
    raise NotImplementedError  # PART 2


if __name__ == "__main__":
    import sys

    sys.exit(main(sys.argv[1:]))
