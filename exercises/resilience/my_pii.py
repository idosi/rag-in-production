"""EXERCISE 4-3: hide personal data (PII) BEFORE the question goes anywhere.

Run the tests:   uv run pytest exercises/resilience/test_my_pii.py -q
They all fail now. Make them pass one by one, and commit after each green test.

WHY
    Today the question is sent to Claude exactly as the user typed it, and it is also the
    key of the answer cache. "my email is dana@corp.com, why does my endpoint return 422?"
    sends Dana's email to a third party. The fix is one function that runs FIRST in /ask:
    before retrieval, before the LLM, before the cache. Everything after it only ever sees
    "[EMAIL]".

    The hard part is not catching PII. It is NOT catching things that only look like it:
    our users ask about FastAPI, so questions are full of numbers: versions (0.115.6),
    ports (8000), ids in code (item_id = 123456789). A redactor that eats those breaks the
    product. So half the tests below are "this must stay as it is".

PART 1 (tests 1-2):  emails  ->  "[EMAIL]"
    something@domain.tld  (letters, digits, . _ % + - before the @; a dot in the domain)

PART 2 (tests 3-5):  Israeli mobile numbers  ->  "[PHONE]"
    05X then 7 digits, with optional "-" or " " separators:    0521234567, 052-1234567,
    052-123-4567, 052 123 4567.   International: +972 instead of the 0:   +972-52-1234567,
    +972521234567.  Must NOT be part of a longer run of digits.

PART 3 (tests 6-8):  Israeli ID numbers (teudat zehut)  ->  "[ID]"
    Exactly 9 digits, not part of a longer number, AND the check digit is valid:
        multiply the digits by 1,2,1,2,1,2,1,2,1 (left to right)
        if a product is > 9, add its two digits (12 -> 1+2 = 3), or just subtract 9
        valid if the total % 10 == 0
    Example: 123456782 -> 1,4,3,8,5,3,7,7,2 -> 40 -> valid.   123456789 -> 47 -> NOT an ID.
    Write is_valid_israeli_id(digits) first (test 6), then use it in redact_pii.

PART 4 (tests 9-11):  redact_pii(text) -> tuple[str, dict[str, int]]
    Returns the cleaned text AND how many of each kind were replaced, always all three keys:
        {"EMAIL": 1, "PHONE": 0, "ID": 0}
    The counts are what we LOG ("2 emails hidden"), never the values themselves.

HINTS (open one at a time, only when stuck)
    1. re.subn(pattern, replacement, text) returns (new_text, number_of_replacements).
    2. "Not part of a longer number": the lookarounds (?<!\\d) and (?!\\d). Why not \\b here?
       (Hint: is "_" a word character? Think about "id_123456782".)
    3. For the ID you need a decision per match: re.sub accepts a FUNCTION as the replacement.
       It gets a match object and returns the replacement string (or the original match
       text to keep it). Count inside it with a nonlocal or a list.
    4. Order matters: redact emails and phones before IDs. Why can not a phone become an ID?

THINK ABOUT (we discuss after the tests are green)
    - What can regex never catch? ("my son Dani", a street address.) What do real systems
      add? (An NER model, e.g. Microsoft Presidio.)
    - We hide PII from the LLM. Where else could the original question leak? (Logs, cache,
      eval data, error messages, the provider's own retention.)
    - The user asks "why does my email field reject dana@corp.com?". After redaction the model
      sees "[EMAIL]". Does the answer get worse? Is that a price worth paying?
"""

import re  # noqa: F401  (you will need it)


def is_valid_israeli_id(digits: str) -> bool:
    raise NotImplementedError  # PART 3


def redact_pii(text: str) -> tuple[str, dict[str, int]]:
    raise NotImplementedError  # PARTS 1, 2, 4
