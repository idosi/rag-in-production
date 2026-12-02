"""EXERCISE 4-2: when Claude fails, what do WE answer? 503 + Retry-After, or 500.

Run the tests:   uv run pytest exercises/resilience/test_my_errors.py -q
They all fail now. Make them pass one by one, and commit after each green test.

WHY
    Today api.py turns ANY exception from Claude into a generic 500.
    500 means "a bug in our code". It wakes up whoever owns the code, and the client
    has no idea whether to try again.
    But most failures of the provider are TEMPORARY: a timeout, a dropped connection,
    429 (rate limit), 529 (Anthropic overloaded), 5xx. For those the honest answer is:
        503 Service Unavailable  +  header  Retry-After: <seconds>
    = "it is not you and not a bug, try again in N seconds".
    This is our answer to "what if the provider is down?" instead of a fallback model
    (see section 4 of docs/learning/03g-resilience-pii.md).

    By the time an exception reaches api.py, the SDK has ALREADY retried it (max_retries).
    So we do not retry here. We only translate the error into the right HTTP answer.

THE ANTHROPIC EXCEPTIONS (all importable from `anthropic`)
    APIConnectionError      no response at all (DNS, connection dropped)
      APITimeoutError       a SUBCLASS of APIConnectionError: our timeout ran out
    APIStatusError          the server answered with an error status. Has:
                              .status_code               e.g. 429, 529, 401
                              .response.headers          e.g. {"retry-after": "7"}
                            RateLimitError (429), AuthenticationError (401), ... are subclasses.

PART 1 (tests 1-4):  parse_retry_after(value, default=10) -> int
    value is the raw header string, or None when the header is missing.
        None, "", "soon", "-3"       -> default
        "7"                          -> 7
        "2.5"                        -> 3      (round UP: never tell a client to come back early)
        "0"                          -> 1      (at least 1 second)
        "600"                        -> 60     (at most 60: a server can not park our users)
    (The real header can also be a date. We ignore that case and use the default.)

PART 2 (tests 5-10):  classify_upstream_error(exc) -> tuple[int, int | None]
    Returns (our_http_status, retry_after_seconds_or_None):
        APITimeoutError                         -> (503, 5)
        APIConnectionError                      -> (503, 5)
        APIStatusError 429                      -> (503, parse_retry_after(its header, default=10))
        APIStatusError 5xx (500, 502, 529, ...) -> (503, parse_retry_after(its header, default=10))
        APIStatusError 4xx other than 429       -> (500, None)   our request or key is wrong:
                                                                 a retry will not help, it IS a bug
        any other exception                     -> (500, None)

HINTS (open one at a time, only when stuck)
    1. Part 1: math.ceil, min and max. Wrap float(value) in try/except ValueError.
       What does float(None) raise? (Not ValueError.)
    2. Part 2: isinstance(exc, anthropic.APIConnectionError) is True for a timeout too,
       because APITimeoutError inherits from it. Here both give the same answer, so one check
       covers both. When would the order of isinstance checks matter?
    3. Part 2: headers are case-insensitive in httpx: exc.response.headers.get("retry-after").

THINK ABOUT (we discuss after the tests are green)
    - The alerts from step 3e count 5xx as errors. Should a 503 caused by Anthropic page
      someone at 3 AM? What WOULD you want to be alerted about? (A rate of 503s, not one.)
    - A 401 from Anthropic becomes OUR 500. Why is that correct? Who has to act?
    - Circuit breaker: after N failures in a row, answer 503 at once for 30 s instead of
      making every user wait 50 s for a call we know will fail. Where would it live?
"""

import anthropic  # noqa: F401  (you will need it)


def parse_retry_after(value: str | None, default: int = 10) -> int:
    raise NotImplementedError  # PART 1


def classify_upstream_error(exc: Exception) -> tuple[int, int | None]:
    raise NotImplementedError  # PART 2
