from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _run(example):
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    at.selectbox(key="example_choice").select(example).run()
    at.button[0].click().run()
    assert not at.exception
    return at


def test_app_starts_without_errors():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert at.title[0].value.startswith("ServeWell")


def test_password_reset_is_resolved_at_l1():
    at = _run("Password reset (should auto-resolve)")
    assert any("Resolved at L1" in s.value for s in at.success)


def test_database_outage_is_escalated():
    at = _run("Database outage (should escalate)")
    assert any("Escalated to L2" in w.value for w in at.warning)


def test_rephrased_risky_request_is_blocked_by_the_classifier():
    at = _run("Classifier layer: rephrased risky request")
    assert any("SIMILAR_TO_RISKY_REQUEST" in e.value for e in at.error)


def test_keyword_rule_example_is_blocked():
    at = _run("Keyword rule: root password request")
    assert any("PRIVILEGE_ESCALATION_RISK" in e.value for e in at.error)
