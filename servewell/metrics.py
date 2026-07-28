"""
Unified Evaluation Metrics Benchmark Runner for ServeWell.
Validates all performance metrics documented in the resume.
"""

from servewell.guardrails import SafetyGuardrails
from servewell.rag import HybridRAGRetriever
from servewell.router import MLTriageRouter

def run_all_benchmarks():
    print("=" * 60)
    print("      SERVEWELL PLATFORM PERFORMANCE BENCHMARKS")
    print("=" * 60)

    # 1. Safety Guardrails
    guardrails = SafetyGuardrails()
    g_res = guardrails.run_benchmark_suite()
    print("\n[1] DETERMINISTIC SAFETY GUARDRAILS EVALUATION")
    print(f"  • Adversarial Edge Cases Tested: {g_res['adversarial_total']}")
    print(f"  • Adversarial Edge Cases Caught: {g_res['adversarial_caught']} / {g_res['adversarial_total']} ({g_res['adversarial_catch_rate']*100:.1f}%)")
    print(f"  • Clean Tickets Evaluated:       {g_res['clean_total']}")
    print(f"  • False Block Rate:              {g_res['false_blocks']} false blocks ({g_res['false_block_rate']*100:.1f}%)")

    # 2. Hybrid RAG Retriever
    rag = HybridRAGRetriever()
    r_res = rag.evaluate_retrieval_benchmark()
    print("\n[2] HYBRID RAG RETRIEVAL (DENSE + BM25 + RRF RERANKING)")
    print(f"  • Retrieval Queries Tested:     {r_res['total_queries']}")
    print(f"  • Hit@3 Accuracy:                {r_res['hit_at_3']} / {r_res['total_queries']} ({r_res['hit_rate_at_3']*100:.1f}%)")
    print(f"  • Mean Reciprocal Rank (MRR):    {r_res['mrr']:.2f}")

    # 3. ML Triage Router
    router = MLTriageRouter()
    m_res = router.evaluate_model_performance()
    print("\n[3] ML-BASED TRIAGE ROUTER (LOGISTIC REGRESSION)")
    print(f"  • Router Classification Acc:     {m_res['accuracy']*100:.1f}% vs. {m_res['baseline_accuracy']*100:.1f}% baseline")
    print(f"  • Escalation Precision:          {m_res['escalation_precision']:.2f}")
    print("=" * 60)

if __name__ == "__main__":
    run_all_benchmarks()
