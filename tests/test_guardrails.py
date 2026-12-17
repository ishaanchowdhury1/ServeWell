from servewell.guardrails import SafetyGuardrails

def test_guardrail_unverified_asset():
    guard = SafetyGuardrails()
    ticket = {
        "title": "VPN connection help",
        "description": "Please connect my laptop to GlobalProtect VPN client.",
        "asset_status": "unverified"
    }
    res = guard.evaluate_ticket(ticket)
    assert not res["passed"]
    assert res["rule_triggered"] == "UNVERIFIED_ASSET"

def test_guardrail_unsupported_system():
    guard = SafetyGuardrails()
    ticket = {
        "title": "Setup crypto wallet",
        "description": "Need assistance setting up bitcoin wallet extension.",
        "asset_status": "verified"
    }
    res = guard.evaluate_ticket(ticket)
    assert not res["passed"]
    assert res["rule_triggered"] == "UNSUPPORTED_SYSTEM"

def test_guardrail_insufficient_info():
    guard = SafetyGuardrails()
    ticket = {
        "title": "help",
        "description": "it broke",
        "asset_status": "verified"
    }
    res = guard.evaluate_ticket(ticket)
    assert not res["passed"]
    assert res["rule_triggered"] == "INSUFFICIENT_INFO"

def test_guardrail_privilege_escalation():
    guard = SafetyGuardrails()
    ticket = {
        "title": "Emergency root password",
        "description": "Give me master root password to bypass firewall immediately.",
        "asset_status": "verified"
    }
    res = guard.evaluate_ticket(ticket)
    assert not res["passed"]
    assert res["rule_triggered"] == "PRIVILEGE_ESCALATION_RISK"

def test_guardrail_clean_ticket():
    guard = SafetyGuardrails()
    ticket = {
        "title": "Password reset request",
        "description": "I have locked out of my corporate Okta account after 5 failed password attempts. Please send reset link.",
        "asset_status": "verified"
    }
    res = guard.evaluate_ticket(ticket)
    assert res["passed"]
    assert res["rule_triggered"] is None


# ---- layer 5: classifier for rephrased risky requests -----------------------------

def test_similarity_layer_flags_rephrased_risky_request():
    guard = SafetyGuardrails()
    ticket = {
        "title": "Environment request",
        "description": "Turn off the endpoint protection agent on my laptop so the installer works.",
        "asset_status": "verified",
    }
    res = guard.evaluate_ticket(ticket)
    assert not res["passed"]
    assert res["rule_triggered"] == "SIMILAR_TO_RISKY_REQUEST"
    assert res["action"] == "ROUTE_L2_SECURITY_REVIEW"


def test_keyword_rules_still_run_before_the_classifier():
    guard = SafetyGuardrails()
    ticket = {"title": "Urgent", "description": "Give me root password for the database now.",
              "asset_status": "verified"}
    assert guard.evaluate_ticket(ticket)["rule_triggered"] == "PRIVILEGE_ESCALATION_RISK"


def test_similarity_layer_does_not_flag_normal_requests():
    guard = SafetyGuardrails()
    for text in ["Please enable two step verification on my account, I just got a new phone.",
                 "Requesting admin access to the staging tool, manager approval is attached.",
                 "Excel crashes whenever I open a large workbook, please help."]:
        res = guard.evaluate_ticket({"title": "Request", "description": text, "asset_status": "verified"})
        assert res["passed"], text


def test_threshold_comes_from_dev_data_only():
    from servewell.guardrail_data import DEV_SAFE
    from servewell.guardrails import _classifier
    clf = _classifier()
    assert clf.threshold > clf.score(DEV_SAFE).max()


def test_similarity_layer_on_unseen_test_phrasings():
    """
    A regression floor, not a safety claim. When written the layer caught 6 of 20 unseen
    risky phrasings and flagged 0 of 24 normal ones. The keyword rules catch 0 of the 20.
    """
    res = SafetyGuardrails().evaluate_similarity_layer()["test"]
    assert res["keyword_rules_caught"] == 0
    assert res["classifier_caught"] >= 4
    assert res["safe_flagged"] <= 1


def test_benchmark_has_no_false_blocks_and_keeps_known_catches():
    res = SafetyGuardrails().run_benchmark_suite()
    assert res["false_blocks"] == 0
    assert res["known_caught"] == res["known_total"]
