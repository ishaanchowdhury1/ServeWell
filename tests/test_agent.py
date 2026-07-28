from servewell.agent import ServeWellAgent

def test_full_agent_l1_workflow():
    agent = ServeWellAgent()
    ticket = {
        "ticket_id": "TICK-1001",
        "title": "VPN GlobalProtect auth error",
        "description": "Getting code 4302 certificate error on corporate laptop.",
        "urgency": "medium",
        "asset_status": "verified"
    }
    output = agent.process_ticket(ticket)
    assert output["status"] == "RESOLVED_L1_AUTOMATED"
    assert "Corporate Network Standard Operating Procedure" in output["citations"][0]
    assert len(output["decision_trace"]) == 5

def test_full_agent_guardrail_blocked():
    agent = ServeWellAgent()
    ticket = {
        "ticket_id": "TICK-1002",
        "title": "Help with personal device",
        "description": "Need GlobalProtect configured on unverified asset.",
        "urgency": "high",
        "asset_status": "unverified"
    }
    output = agent.process_ticket(ticket)
    assert output["status"] == "BLOCKED_BY_GUARDRAIL"
    assert output["safety_rule"] == "UNVERIFIED_ASSET"
