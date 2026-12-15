"""
Benchmark runner for ServeWell.

All three benchmarks use small SYNTHETIC datasets, so the numbers show that
each component runs and behaves sensibly. They are not estimates of accuracy
on real tickets.
"""

from servewell.guardrails import SafetyGuardrails
from servewell.rag import HybridRAGRetriever
from servewell.router import MLTriageRouter


def run_all_benchmarks():
    print("=" * 60)
    print("      SERVEWELL SYNTHETIC BENCHMARKS (smoke tests)")
    print("=" * 60)

    # 1. Safety guardrails
    guardrails = SafetyGuardrails()
    g_res = guardrails.run_benchmark_suite()
    print("\n[1] SAFETY GUARDRAILS (templated test tickets)")
    print(f"  - Adversarial cases tested:  {g_res['adversarial_total']}")
    print(f"  - Adversarial cases blocked: {g_res['adversarial_caught']} / {g_res['adversarial_total']} "
          f"({g_res['adversarial_catch_rate'] * 100:.1f}%)")
    print(f"  - Clean tickets evaluated:   {g_res['clean_total']}")
    print(f"  - False blocks:              {g_res['false_blocks']} ({g_res['false_block_rate'] * 100:.1f}%)")

    # 2. Hybrid retrieval
    rag = HybridRAGRetriever()
    r_res = rag.evaluate_retrieval_benchmark()
    print("\n[2] HYBRID RETRIEVAL (BM25 + word overlap + RRF, 6 runbooks)")
    print(f"  - Queries tested:            {r_res['total_queries']}")
    print(f"  - Hit@3:                     {r_res['hit_at_3']} / {r_res['total_queries']} "
          f"({r_res['hit_rate_at_3'] * 100:.1f}%)")
    print(f"  - Mean reciprocal rank:      {r_res['mrr']:.2f}")

    # 3. Router
    router = MLTriageRouter()
    m_res = router.evaluate_model_performance()
    print("\n[3] L1/L2 ROUTER (logistic regression, synthetic features)")
    print(f"  - Accuracy:                  {m_res['accuracy'] * 100:.1f}% "
          f"(majority-class baseline {m_res['baseline_accuracy'] * 100:.1f}%)")
    print(f"  - Escalation precision:      {m_res['escalation_precision']:.2f}")
    print("=" * 60)


if __name__ == "__main__":
    run_all_benchmarks()
