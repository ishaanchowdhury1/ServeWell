"""
Main Autonomous IT Helpdesk Triage Agent Orchestrator.
Combines Ingestion, Safety Guardrails, Hybrid RAG Retrieval, ML Routing, and Resolution Synthesis.
Produces grounded step-by-step resolutions with citations and full auditable decision trace.
"""

from typing import Dict, Any, List
from servewell.guardrails import SafetyGuardrails
from servewell.rag import HybridRAGRetriever
from servewell.router import MLTriageRouter

class ServeWellAgent:
    def __init__(self):
        self.guardrails = SafetyGuardrails()
        self.rag = HybridRAGRetriever()
        self.router = MLTriageRouter()

    def process_ticket(self, ticket: Dict[str, Any]) -> Dict[str, Any]:
        """
        Executes end-to-end incident triage workflow:
        Step 1: Ticket Ingestion & Metadata Enrichment
        Step 2: Safety Guardrail Evaluation (Unverified asset, unsupported system, insufficient info, privilege risk)
        Step 3: Hybrid retrieval (BM25 + LSA vectors, merged with Reciprocal Rank Fusion)
        Step 4: ML Triage Router Classification (L1 vs L2)
        Step 5: Grounded Step-by-Step Resolution Generation with Source Citations & Audit Trace
        """
        decision_trace: List[Dict[str, Any]] = []

        # Step 1: Ingestion & Enrichment
        ticket_id = ticket.get("ticket_id", "TICK-9901")
        title = ticket.get("title", "Untitled Ticket")
        description = ticket.get("description", "")
        asset_status = ticket.get("asset_status", "verified")
        urgency = ticket.get("urgency", "medium")

        decision_trace.append({
            "step": "1. INGESTION_AND_ENRICHMENT",
            "status": "COMPLETED",
            "details": f"Ingested ticket {ticket_id}: '{title}' | Urgency: {urgency} | Asset Status: {asset_status}"
        })

        # Step 2: Deterministic Safety Guardrail Check
        safety_eval = self.guardrails.evaluate_ticket(ticket)
        if not safety_eval["passed"]:
            decision_trace.append({
                "step": "2. SAFETY_GUARDRAIL_EVALUATION",
                "status": "BLOCKED",
                "triggered_rule": safety_eval["rule_triggered"],
                "details": f"Safety Policy Tripped: {safety_eval['reason']}"
            })
            return {
                "ticket_id": ticket_id,
                "status": "BLOCKED_BY_GUARDRAIL",
                "resolution_type": "GUARDRAIL_TRIGGERED",
                "safety_rule": safety_eval["rule_triggered"],
                "message": safety_eval["reason"],
                "suggested_action": safety_eval["action"],
                "decision_trace": decision_trace,
                "citations": []
            }

        decision_trace.append({
            "step": "2. SAFETY_GUARDRAIL_EVALUATION",
            "status": "PASSED",
            "details": "All deterministic safety guardrails cleared cleanly. Device verified."
        })

        # Step 3: Hybrid retrieval (BM25 + LSA, merged with RRF)
        query = f"{title} {description}"
        retrieved_results = self.rag.search(query, top_k=2)

        decision_trace.append({
            "step": "3. HYBRID_RAG_RETRIEVAL",
            "status": "COMPLETED",
            "top_runbook_id": retrieved_results[0]["runbook"]["id"] if retrieved_results else "None",
            "details": f"Retrieved {len(retrieved_results)} runbooks using BM25 + LSA with Reciprocal Rank Fusion. Top Match: {retrieved_results[0]['runbook']['title'] if retrieved_results else 'N/A'}"
        })

        # Step 4: ML triage router (logistic regression)
        route_eval = self.router.route_ticket(ticket)

        decision_trace.append({
            "step": "4. ML_TRIAGE_CLASSIFICATION",
            "status": "COMPLETED",
            "prediction": route_eval["decision"],
            "confidence": route_eval["confidence_score"],
            "details": route_eval["reasoning"]
        })

        # Step 5: Resolution Synthesis & Citation Linking
        if not retrieved_results:
            return {
                "ticket_id": ticket_id,
                "status": "NO_RUNBOOK_FOUND",
                "resolution_type": "ESCALATE_TO_L2",
                "message": "No matching runbook found in knowledge base. Ticket routed to Tier 2 Engineering.",
                "decision_trace": decision_trace,
                "citations": []
            }

        top_runbook = retrieved_results[0]["runbook"]
        citations = [top_runbook["citation"]]

        if route_eval["decision"] == "L1_AUTO_RESOLUTION":
            resolution_steps = top_runbook["steps"]
            resolution_text = f"Grounded Step-by-Step Resolution (via {top_runbook['id']}):\n" + "\n".join([f"{i+1}. {step}" for i, step in enumerate(resolution_steps)])
            status_summary = "RESOLVED_L1_AUTOMATED"
        else:
            resolution_text = f"Escalated to Tier 2 Engineering ({top_runbook['category']}).\nInitial Diagnostic Context: Identified potential issue related to '{top_runbook['title']}'. Runbook {top_runbook['id']} attached for L2 technician reference."
            status_summary = "ESCALATED_L2"

        decision_trace.append({
            "step": "5. RESOLUTION_SYNTHESIS",
            "status": "COMPLETED",
            "resolution_summary": status_summary,
            "details": f"Generated grounded resolution referencing {top_runbook['id']} with full audit trace."
        })

        return {
            "ticket_id": ticket_id,
            "status": status_summary,
            "triage_level": route_eval["target_level"],
            "confidence_score": route_eval["confidence_score"],
            "resolution": resolution_text,
            "runbook_used": top_runbook,
            "citations": citations,
            "hybrid_rag_metrics": {
                "rrf_score": retrieved_results[0]["rrf_score"],
                "bm25_score": retrieved_results[0]["bm25_score"],
                "dense_score": retrieved_results[0]["dense_score"],
                "rerank_score": retrieved_results[0]["rerank_score"]
            },
            "ml_router_metrics": route_eval,
            "decision_trace": decision_trace
        }
