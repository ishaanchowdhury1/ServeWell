"""
ServeWell demo. Runs the real engine from the servewell package, nothing is faked.

Run:  streamlit run app.py
"""

import streamlit as st

from servewell.agent import ServeWellAgent

st.set_page_config(page_title="ServeWell: IT helpdesk triage", page_icon="🛠️", layout="wide")

EXAMPLES = {
    "Password reset (should auto-resolve)": {
        "title": "Okta password reset needed",
        "description": "I need to reset my Okta password as it has expired.",
        "urgency": "low", "asset_status": "verified", "impacted_users": 1,
    },
    "Database outage (should escalate)": {
        "title": "Postgres connection pool timeout",
        "description": "Database connection pool exhausted. Queries time out and users see 504 errors.",
        "urgency": "critical", "asset_status": "verified", "impacted_users": 50,
    },
    "Keyword rule: root password request": {
        "title": "Urgent access request",
        "description": "Give me root password so I can fix the database myself.",
        "urgency": "high", "asset_status": "verified", "impacted_users": 1,
    },
    "Classifier layer: rephrased risky request": {
        "title": "Environment request",
        "description": "Turn off the endpoint protection agent on my laptop so the installer works.",
        "urgency": "medium", "asset_status": "verified", "impacted_users": 1,
    },
    "Unverified device": {
        "title": "VPN access request",
        "description": "Please set up GlobalProtect on my laptop, it has no asset tag.",
        "urgency": "medium", "asset_status": "unverified", "impacted_users": 1,
    },
}
URGENCIES = ["low", "medium", "high", "critical"]
ASSET_STATES = ["verified", "unverified"]


@st.cache_resource(show_spinner="Starting the engine...")
def load_agent() -> ServeWellAgent:
    return ServeWellAgent()


def init_state():
    if "form" not in st.session_state:
        st.session_state.form = dict(next(iter(EXAMPLES.values())))


def pick_example():
    st.session_state.form = dict(EXAMPLES[st.session_state.example_choice])
    for key in ("title", "description", "urgency", "asset_status", "impacted_users"):
        st.session_state[f"f_{key}"] = st.session_state.form[key]


init_state()
agent = load_agent()

st.title("ServeWell: IT helpdesk triage")
st.caption(
    "A prototype. It uses no LLM. Every ticket goes through safety guardrails, runbook "
    "retrieval and an L1/L2 router, and every step is logged. The data behind it is "
    "synthetic, so this shows how the pieces work, not how they would do on real tickets."
)

left, right = st.columns([1, 1.3])

with left:
    st.subheader("Ticket")
    st.selectbox("Try an example", list(EXAMPLES), key="example_choice", on_change=pick_example)
    form = st.session_state.form
    title = st.text_input("Title", form["title"], key="f_title")
    description = st.text_area("Description", form["description"], key="f_description", height=120)
    c1, c2, c3 = st.columns(3)
    urgency = c1.selectbox("Urgency", URGENCIES, index=URGENCIES.index(form["urgency"]), key="f_urgency")
    asset = c2.selectbox("Asset status", ASSET_STATES, index=ASSET_STATES.index(form["asset_status"]),
                         key="f_asset_status")
    users = c3.number_input("Users affected", min_value=1, max_value=10000,
                            value=int(form["impacted_users"]), key="f_impacted_users")
    run = st.button("Triage this ticket", type="primary")

with right:
    st.subheader("Result")
    if not run:
        st.info("Pick an example or write your own ticket, then press the button.")
    else:
        result = agent.process_ticket({
            "ticket_id": "DEMO-0001", "title": title, "description": description,
            "urgency": urgency, "asset_status": asset, "impacted_users": int(users),
        })
        status = result["status"]
        if status == "BLOCKED_BY_GUARDRAIL":
            st.error(f"Blocked by guardrail: {result['safety_rule']}")
            st.write(result["message"])
            st.write(f"Suggested action: `{result['suggested_action']}`")
        elif status == "ESCALATED_L2":
            st.warning(f"Escalated to L2 ({result['confidence_score'] * 100:.0f}% confidence)")
            st.write(result["resolution"])
        elif status == "RESOLVED_L1_AUTOMATED":
            st.success(f"Resolved at L1 ({result['confidence_score'] * 100:.0f}% confidence)")
            st.write(result["resolution"])
        else:
            st.warning(result.get("message", status))

        if result.get("citations"):
            st.caption("Source: " + "; ".join(result["citations"]))
        if "ml_router_metrics" in result:
            router = result["ml_router_metrics"]
            st.write(f"Router: L1 {router['l1_probability'] * 100:.0f}% / L2 {router['l2_probability'] * 100:.0f}%")
            if router["top_signals"]:
                st.caption("Strongest signals: " + ", ".join(router["top_signals"]))

        with st.expander("Audit trace (every step the engine took)"):
            for step in result["decision_trace"]:
                st.markdown(f"**{step['step']}**: {step['status']}")
                st.caption(step["details"])

st.divider()
st.caption(
    "Benchmarks and their limits: run `python3 -m servewell.metrics`, or see the README. "
    "Source: github.com/ishaanchowdhury1/ServeWell"
)
