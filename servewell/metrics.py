"""
Benchmark runner for ServeWell.

All benchmarks use small SYNTHETIC datasets written by the project author, so the
numbers show that each component runs and how the methods compare on a small set.
They are not estimates of accuracy on real tickets.

Run:  python3 -m servewell.metrics
"""

import warnings

from servewell.eval_data import DEV_QUERIES, TEST_QUERIES
from servewell.guardrails import SafetyGuardrails
from servewell.rag import MODES, HybridRAGRetriever
from servewell.router import MLTriageRouter

MODE_LABELS = {
    "bm25": "BM25 only",
    "overlap": "Word overlap only",
    "lsa": "LSA vectors only",
    "hybrid": "BM25 + LSA (RRF)  <- default",
    "hybrid_overlap": "BM25 + word overlap (RRF)  <- old default",
}


def _print_retrieval_table(title, results):
    print(f"\n  {title}")
    print(f"  {'method':42s} {'hit@1':>6s} {'hit@3':>6s} {'MRR':>6s}")
    for mode in MODES:
        r = results[mode]
        print(f"  {MODE_LABELS[mode]:42s} {r['hit_at_1']:6.2f} {r['hit_at_3']:6.2f} {r['mrr']:6.2f}")


def run_all_benchmarks():
    warnings.filterwarnings("ignore")
    print("=" * 72)
    print("      SERVEWELL SYNTHETIC BENCHMARKS (small, author-written data)")
    print("=" * 72)

    # 1. Safety guardrails
    guardrails = SafetyGuardrails()
    g_res = guardrails.run_benchmark_suite()
    print("\n[1] SAFETY GUARDRAILS (templated test tickets)")
    print(f"  - Adversarial cases tested:  {g_res['adversarial_total']}")
    print(f"  - Adversarial cases blocked: {g_res['adversarial_caught']} / {g_res['adversarial_total']} "
          f"({g_res['adversarial_catch_rate'] * 100:.1f}%)")
    print(f"  - Clean tickets evaluated:   {g_res['clean_total']}")
    print(f"  - False blocks:              {g_res['false_blocks']} ({g_res['false_block_rate'] * 100:.1f}%)")

    # 2. Retrieval comparison
    rag = HybridRAGRetriever()
    print(f"\n[2] RETRIEVAL ({len(rag.runbooks)} runbooks, "
          f"{len(DEV_QUERIES)} dev queries, {len(TEST_QUERIES)} held-out test queries)")
    print("  The test queries were not used to choose any setting.")
    _print_retrieval_table("DEV set", rag.compare_methods(DEV_QUERIES))
    _print_retrieval_table("TEST set (held out)", rag.compare_methods(TEST_QUERIES))
    print("\n  With 30 queries, one query is 3.3 points, so differences of one or")
    print("  two queries between methods are noise.")

    misses = rag.evaluate(TEST_QUERIES)["misses"]
    if misses:
        print(f"\n  Test queries the default method missed in its top 3 ({len(misses)}):")
        for m in misses:
            print(f"   - expected {m['expected']}, got {m['got_top3']}: {m['query'][:70]}")

    # 3. Router
    router = MLTriageRouter()
    m_res = router.evaluate_model_performance()
    print("\n[3] L1/L2 ROUTER (logistic regression, synthetic features)")
    print(f"  - Accuracy:                  {m_res['accuracy'] * 100:.1f}% "
          f"(majority-class baseline {m_res['baseline_accuracy'] * 100:.1f}%)")
    print(f"  - Escalation precision:      {m_res['escalation_precision']:.2f}")
    print("  - Both batches come from the same made-up distribution, so this only")
    print("    shows the model trains; it says nothing about real tickets.")
    print("=" * 72)


if __name__ == "__main__":
    run_all_benchmarks()
