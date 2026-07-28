"""
IT Runbooks Knowledge Base Dataset for Hybrid RAG Retrieval.
Contains enterprise IT documentation, resolution steps, and asset verification requirements.
"""

from typing import List, Dict, Any

RUNBOOKS_DATA: List[Dict[str, Any]] = [
    {
        "id": "RB-101",
        "title": "Corporate VPN Connection & Authentication Troubleshooting",
        "category": "Network & Security",
        "keywords": ["vpn", "globalprotect", "mfa", "tunnel error", "network disconnect", "sso", "anyconnect"],
        "prerequisites": ["Valid employee credentials", "Registered corporate asset tag"],
        "steps": [
            "Verify network interface is active and local gateway is reachable (ping 1.1.1.1).",
            "Clear cached SSO authentication tokens in GlobalProtect / Cisco AnyConnect client.",
            "Confirm corporate device asset ID matches CMDB registry.",
            "Re-authenticate via Push Notification on Duo/Okta MFA app.",
            "If error code is 4302 (Certificate Mismatch), run 'gpupdate /force' or refresh client certs."
        ],
        "target_level": "L1",
        "verified_asset_required": True,
        "citation": "Corporate Network Standard Operating Procedure Sec-4.2"
    },
    {
        "id": "RB-102",
        "title": "Enterprise Active Directory & SSO Password Reset Protocol",
        "category": "Identity & Access Management",
        "keywords": ["password reset", "account locked", "active directory", "okta", "auth failure", "expired credentials"],
        "prerequisites": ["Verified identity via secondary manager approval or self-service portal token"],
        "steps": [
            "Check Okta/Active Directory user status for account lockout flag.",
            "Verify user employee ID and department asset correlation.",
            "Trigger self-service password reset workflow link to employee secondary email.",
            "If account is locked due to 5+ failed attempts, initiate 15-minute cool-down or manual admin unlock after verification.",
            "Enforce 16+ character passphrase rule with multi-factor re-registration."
        ],
        "target_level": "L1",
        "verified_asset_required": False,
        "citation": "Identity Governance Runbook IAM-08"
    },
    {
        "id": "RB-103",
        "title": "Database Connection Pool Exhaustion & Query Timeout Escalation",
        "category": "Infrastructure & Database",
        "keywords": ["database", "postgres", "mysql", "connection pool", "timeout", "query latency", "deadlock", "504 gateway"],
        "prerequisites": ["Database Administrator (DBA) level 2 credentials", "Read-only replica access"],
        "steps": [
            "Inspect pg_stat_activity or show processlist to identify blocking queries.",
            "Analyze active connection count against max_connections threshold.",
            "Kill zombie connections exceeding 300s execution threshold.",
            "Escalate to L2 Database Engineering team for query index optimization and pool scaling.",
            "Log incident ticket in DB-ALERTS channel with query plan dump."
        ],
        "target_level": "L2",
        "verified_asset_required": True,
        "citation": "Database Engineering Playbook DB-99"
    },
    {
        "id": "RB-104",
        "title": "Application Memory Leak & Kubernetes Pod CrashLoopBackOff",
        "category": "Cloud & Infrastructure",
        "keywords": ["memory leak", "oomkilled", "kubernetes", "pod crash", "docker", "microservice", "high memory usage"],
        "prerequisites": ["Kubernetes Cluster Access", "Datadog / Prometheus observability dashboard"],
        "steps": [
            "Check pod describe events for OOMKilled exit code 137.",
            "Obtain heap dump / memory profile snapshot prior to pod restart.",
            "Increase memory request/limit temporarily in deployment manifest if traffic spike is confirmed.",
            "Escalate to L2 Application Development Team with memory heap dump and stack trace.",
            "Monitor container restart metrics across nodes."
        ],
        "target_level": "L2",
        "verified_asset_required": True,
        "citation": "Kubernetes Site Reliability Engineering Guide SRE-12"
    },
    {
        "id": "RB-105",
        "title": "Unrecognized / Unverified Asset Hardware Security Quarantine",
        "category": "Security & Compliance",
        "keywords": ["unverified asset", "unknown device", "mac address mismatch", "hardware security", "rogue laptop", "quarantine"],
        "prerequisites": ["InfoSec Incident Response Team approval"],
        "steps": [
            "Isolate unknown device MAC address at network switch / Access Point level.",
            "Do NOT issue resolutions or grant credentials to unverified hardware assets.",
            "Flag ticket with 'SAFETY_BLOCK: UNVERIFIED_ASSET'.",
            "Notify SecOps team to verify physical device serial number against asset inventory.",
            "Require manager confirmation before remote onboarding."
        ],
        "target_level": "L2",
        "verified_asset_required": True,
        "citation": "Enterprise Cyber Defense Guardrail Policy SEC-01"
    },
    {
        "id": "RB-106",
        "title": "Software License Provisioning & Access Request (Slack, Zoom, Jira)",
        "category": "SaaS & Productivity",
        "keywords": ["software request", "jira access", "slack license", "zoom pro", "adobe creative cloud", "license allocation"],
        "prerequisites": ["Department cost center approval"],
        "steps": [
            "Verify manager approval badge on ticket.",
            "Check available enterprise licenses in Okta SaaS manager.",
            "Assign automated provision role via Okta app group.",
            "Send confirmation email to user with login instructions."
        ],
        "target_level": "L1",
        "verified_asset_required": False,
        "citation": "IT Service Request Guide IT-204"
    }
]


def get_all_runbooks() -> List[Dict[str, Any]]:
    return RUNBOOKS_DATA
