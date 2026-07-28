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
