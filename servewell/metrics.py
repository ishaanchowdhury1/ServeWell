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
    print(f"  - Known phrasings blocked:   {g_res['known_caught']} / {g_res['known_total']}")
    print(f"  - Evasive rephrasings blocked: {g_res['evasive_caught']} / {g_res['evasive_total']} "
          "(these 6 are dev data for layer 5, so this is not a fair test)")
    print(f"  - Clean tickets evaluated:   {g_res['clean_total']}")
    print(f"  - False blocks:              {g_res['false_blocks']} ({g_res['false_block_rate'] * 100:.1f}%)")

    sim = guardrails.evaluate_similarity_layer()
    print("\n  Layer 5 (text classifier for rephrased risky requests), on phrasings the keyword rules miss:")
    print(f"  {'set':6s} {'risky':>6s} {'keyword rules':>14s} {'layer 5':>8s} {'normal tickets wrongly flagged':>32s}")
    for name in ("dev", "test"):
        r = sim[name]
        note = "  (used to set the threshold)" if name == "dev" else "  (written last, evaluated once)"
        print(f"  {name:6s} {r['risky_total']:6d} {r['keyword_rules_caught']:14d} {r['classifier_caught']:8d} "
              f"{r['safe_flagged']:>16d} of {r['safe_total']}{note}")
    print("  With 20 test cases, one case is 5 points, so the test catch rate is only a rough guide.")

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
    m = router.evaluate_model_performance()
    print(f"\n[3] L1/L2 ROUTER (synthetic tickets: {m['n_train']} train, {m['n_test']} test)")
    print("  The test tickets use phrasings never seen in training. Labels carry 8% random")
    print("  noise, so the best possible accuracy is about 92%.")
    print(f"\n  {'model':10s} {'CV accuracy (5-fold)':>24s} {'test acc':>9s} {'precision':>10s} {'recall':>7s}")
    for name in ("keywords", "text"):
        cv, t = m["cv"][name], m["test"][name]
        mark = "  <- selected by CV" if name == m["selected_model"] else ""
        print(f"  {name:10s} {cv['mean'] * 100:15.1f}% +/- {cv['std'] * 100:.1f} {t['accuracy'] * 100:8.1f}% "
              f"{t['escalation_precision']:10.2f} {t['escalation_recall']:7.2f}{mark}")
    print(f"\n  Always guessing the more common class scores {m['baseline_accuracy'] * 100:.1f}% on the test set.")
    print("  These tickets are made up by the project author, so this shows how well each model")
    print("  learns the written labelling policy from text. It is not accuracy on real tickets.")
    print("=" * 72)


if __name__ == "__main__":
    run_all_benchmarks()
