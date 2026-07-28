from servewell.router import MLTriageRouter

def test_l1_routing():
    router = MLTriageRouter()
    ticket = {
        "title": "Okta password reset",
        "description": "I need to reset my Okta password as it has expired.",
        "urgency": "low",
        "asset_status": "verified",
        "impacted_users": 1
    }
    result = router.route_ticket(ticket)
    assert result["target_level"] == "L1"
    assert result["decision"] == "L1_AUTO_RESOLUTION"

def test_l2_escalation_routing():
    router = MLTriageRouter()
    ticket = {
        "title": "Postgres database query connection pool deadlock timeout",
        "description": "Database connection pool exhausted. High query latency and 504 gateway timeout affecting department.",
        "urgency": "critical",
        "asset_status": "verified",
        "impacted_users": 50
    }
    result = router.route_ticket(ticket)
    assert result["target_level"] == "L2"
    assert result["decision"] == "L2_ESCALATION"

def test_router_performance():
    router = MLTriageRouter()
    perf = router.evaluate_model_performance()
    assert perf["accuracy"] >= 0.80
    assert perf["escalation_precision"] >= 0.85
