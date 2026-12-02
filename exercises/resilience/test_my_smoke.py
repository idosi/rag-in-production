"""Tests for exercise 4-4. Do not edit; make them pass by editing my_smoke.py.

Run:   uv run pytest exercises/resilience/test_my_smoke.py -q
"""

from exercises.resilience.my_smoke import NOT_FOUND, QUESTION, REFUSAL, judge_answer, main


def good_body(**changes) -> dict:
    body = {
        "answer": "Give it a default of None: `q: str | None = None` [1].",
        "citations": [
            {"id": 1, "heading": "Optional parameters", "url": "https://x/", "cited": True},
            {"id": 2, "heading": "Other", "url": "https://y/", "cited": False},
        ],
        "usage": {"model": "m", "cache_hit": False, "cost_usd": 0.0081},
    }
    body.update(changes)
    return body


# ---- Part 1: judge_answer ----


def test_1_a_good_answer_passes():
    assert judge_answer(200, good_body()) == []


def test_2_wrong_status_stops_at_once():
    assert judge_answer(503, {"detail": "budget"}) == ["expected status 200, got 503"]
    assert judge_answer(500, {}) == ["expected status 200, got 500"]


def test_3_empty_or_non_answers():
    assert "empty answer" in judge_answer(200, good_body(answer="   "))
    for text in (NOT_FOUND, REFUSAL):
        problems = judge_answer(200, good_body(answer=text))
        assert any(p.startswith("no real answer") for p in problems), text


def test_4_needs_a_cited_source():
    no_cited = [{"id": 1, "heading": "h", "url": "u", "cited": False}]
    assert judge_answer(200, good_body(citations=no_cited)) == ["no cited source"]
    assert judge_answer(200, good_body(citations=[])) == ["no cited source"]


def test_5_cache_hit_is_a_failure_here():
    usage = {"cache_hit": True, "cost_usd": 0.0}
    assert judge_answer(200, good_body(usage=usage)) == [
        "answer came from the cache, Claude was not called"
    ]


def test_6_cost_missing_or_too_high_and_all_problems_reported():
    assert any(p.startswith("cost") for p in judge_answer(200, good_body(usage={})))
    expensive = {"cache_hit": False, "cost_usd": 0.2}
    assert any(p.startswith("cost") for p in judge_answer(200, good_body(usage=expensive)))
    assert judge_answer(200, good_body(usage=expensive), max_cost_usd=0.5) == []
    # Everything wrong at once: every problem is in the list, not just the first one.
    assert len(judge_answer(200, {})) == 3  # empty answer, no cited source, cost missing


# ---- Part 2: main ----


def test_7_no_key_is_a_config_error_and_sends_nothing(monkeypatch, capsys):
    monkeypatch.delenv("SMOKE_API_KEY", raising=False)
    calls = []
    assert main(["https://svc"], send=lambda *a: calls.append(a)) == 2
    assert calls == []
    assert "SMOKE_API_KEY" in capsys.readouterr().out


def test_8_sends_one_question_and_returns_the_exit_code(monkeypatch, capsys):
    monkeypatch.setenv("SMOKE_API_KEY", "k-123")
    calls = []

    def fake_send(url, key, question):
        calls.append((url, key, question))
        return 200, good_body()

    assert main(["https://svc"], send=fake_send) == 0
    assert calls == [("https://svc", "k-123", QUESTION)]

    assert main(["https://svc"], send=lambda *a: (200, good_body(answer=NOT_FOUND))) == 1
    assert "FAIL: no real answer" in capsys.readouterr().out
