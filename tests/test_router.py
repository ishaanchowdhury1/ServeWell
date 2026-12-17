import pytest

from servewell.router import MLTriageRouter
from servewell.ticket_data import ISSUES, generate_tickets, policy_label


@pytest.fixture(scope="module")
def router():
    return MLTriageRouter()


def test_l1_routing(router):
    ticket = {
        "title": "Okta password reset",
        "description": "I need to reset my Okta password as it has expired.",
        "urgency": "low",
        "asset_status": "verified",
        "impacted_users": 1,
    }
    result = router.route_ticket(ticket)
    assert result["target_level"] == "L1"
    assert result["decision"] == "L1_AUTO_RESOLUTION"


def test_l2_escalation_routing(router):
    ticket = {
        "title": "Postgres database query connection pool deadlock timeout",
        "description": "Database connection pool exhausted. High query latency and 504 gateway timeout affecting department.",
        "urgency": "critical",
        "asset_status": "verified",
        "impacted_users": 50,
    }
    result = router.route_ticket(ticket)
    assert result["target_level"] == "L2"
    assert result["decision"] == "L2_ESCALATION"


def test_route_ticket_has_explanation_fields(router):
    ticket = {"title": "VPN drops", "description": "The VPN keeps dropping every few minutes at home."}
    result = router.route_ticket(ticket)
    for key in ("decision", "target_level", "l1_probability", "l2_probability",
                "confidence_score", "model_used", "top_signals", "reasoning"):
        assert key in result
    assert abs(result["l1_probability"] + result["l2_probability"] - 1.0) < 1e-3


def test_ticket_with_missing_fields_does_not_crash(router):
    result = router.route_ticket({"title": "help", "description": "something is wrong with my account"})
    assert result["target_level"] in ("L1", "L2")


def test_generator_is_repeatable_and_labelled():
    a = generate_tickets(50, seed=5, split="train")
    b = generate_tickets(50, seed=5, split="train")
    assert a == b
    assert {t["label"] for t in a} <= {0, 1}


def test_test_split_uses_unseen_phrasings():
    test_titles = {t["title"] for t in generate_tickets(400, 2, "test")}
    train_titles = {t["title"] for t in generate_tickets(400, 1, "train")}
    assert train_titles and test_titles
    assert not (test_titles & train_titles)


def test_every_issue_has_six_phrasings():
    for name, level, phrasings in ISSUES:
        assert level in (0, 1)
        assert len(phrasings) == 6, name


def test_policy_label_rules():
    assert policy_label(level=1, impacted_users=1) == 1   # engineering issue
    assert policy_label(level=0, impacted_users=1) == 0   # simple issue, one person
    assert policy_label(level=0, impacted_users=40) == 1  # wide impact escalates


def test_router_performance_on_unseen_phrasings(router):
    """
    A regression floor on made-up data, not a real-world accuracy claim. When this test
    was written the selected model scored about 0.89 on the held-out tickets.
    """
    perf = router.evaluate_model_performance()
    assert perf["accuracy"] >= 0.85
    assert perf["accuracy"] > perf["baseline_accuracy"] + 0.30
    assert perf["escalation_precision"] >= 0.85
    # Labels have 8% noise, so a score near 100% would mean the data leaked.
    assert perf["accuracy"] <= 0.97


def test_selected_model_is_chosen_by_cross_validation(router):
    perf = router.evaluate_model_performance()
    cv = perf["cv"]
    best = max(cv, key=lambda name: cv[name]["mean"])
    assert perf["selected_model"] == best
