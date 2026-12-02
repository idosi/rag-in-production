"""Tests for exercise 4-3. Do not edit; make them pass by editing my_pii.py.

Run:   uv run pytest exercises/resilience/test_my_pii.py -q
"""

from exercises.resilience.my_pii import is_valid_israeli_id, redact_pii


def clean(text: str) -> str:
    return redact_pii(text)[0]


# ---- Part 1: emails ----


def test_1_email_is_hidden():
    assert clean("I am dana.levi+test@corp.co.il, help") == "I am [EMAIL], help"


def test_2_at_sign_alone_is_not_an_email():
    # Decorators are everywhere in FastAPI questions.
    for text in ("why does @app.get fail?", "use @router.post('/items')", "a @ b"):
        assert clean(text) == text, text


# ---- Part 2: Israeli mobile numbers ----


def test_3_local_formats():
    for phone in ("0521234567", "052-1234567", "052-123-4567", "052 123 4567"):
        assert clean(f"call me {phone} today") == "call me [PHONE] today", phone


def test_4_international_formats():
    for phone in ("+972521234567", "+972-52-1234567", "+972 52 123 4567"):
        assert clean(f"phone: {phone}") == "phone: [PHONE]", phone


def test_5_not_part_of_a_longer_number():
    text = "order 905212345678 failed"  # 12 digits: "0521234567" sits INSIDE them
    assert clean(text) == text


# ---- Part 3: Israeli ID ----


def test_6_check_digit():
    assert is_valid_israeli_id("123456782") is True
    assert is_valid_israeli_id("000000018") is True
    assert is_valid_israeli_id("123456789") is False
    assert is_valid_israeli_id("111111111") is False


def test_7_valid_id_is_hidden():
    assert clean("my id is 123456782.") == "my id is [ID]."
    assert clean("id_123456782") == "id_[ID]"


def test_8_technical_numbers_stay():
    for text in (
        "item_id = 123456789 returns 404",  # 9 digits, bad check digit
        "upgrade to fastapi 0.115.6",  # a version
        "uvicorn on port 8000",  # a port
        "timestamp 1234567890123",  # longer than 9 digits
        "HTTP 422 on /items/42",
    ):
        assert clean(text) == text, text


# ---- Part 4: redact_pii returns the counts ----


def test_9_counts_always_have_all_three_keys():
    assert redact_pii("how do I add a query parameter?") == (
        "how do I add a query parameter?",
        {"EMAIL": 0, "PHONE": 0, "ID": 0},
    )


def test_10_counts_each_kind():
    text = "a@b.io, c@d.com, 0541112222 and 123456782"
    assert redact_pii(text) == (
        "[EMAIL], [EMAIL], [PHONE] and [ID]",
        {"EMAIL": 2, "PHONE": 1, "ID": 1},
    )


def test_11_a_phone_is_never_counted_as_an_id():
    # The digits of a phone must not ALSO be counted (or replaced) as an ID.
    assert redact_pii("052-123-4567") == ("[PHONE]", {"EMAIL": 0, "PHONE": 1, "ID": 0})
