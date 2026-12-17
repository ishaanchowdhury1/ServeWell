import pytest

from servewell.eval_data import DEV_QUERIES, TEST_QUERIES
from servewell.rag import ALL_RUNBOOKS, MODES, HybridRAGRetriever


@pytest.fixture(scope="module")
def rag():
    return HybridRAGRetriever()


def test_knowledge_base_has_30_unique_runbooks():
    ids = [rb["id"] for rb in ALL_RUNBOOKS]
    assert len(ids) == 30
    assert len(set(ids)) == 30
    required = {"id", "title", "category", "keywords", "steps", "target_level",
                "verified_asset_required", "citation"}
    for rb in ALL_RUNBOOKS:
        assert required <= set(rb)
        assert rb["steps"]


def test_every_runbook_has_one_dev_and_one_test_query():
    ids = {rb["id"] for rb in ALL_RUNBOOKS}
    assert {rid for _, rid in DEV_QUERIES} == ids
    assert {rid for _, rid in TEST_QUERIES} == ids
    assert len(DEV_QUERIES) == len(TEST_QUERIES) == 30
    # A query must never appear in both sets.
    assert not ({q for q, _ in DEV_QUERIES} & {q for q, _ in TEST_QUERIES})


def test_hybrid_search_finds_the_vpn_runbook(rag):
    results = rag.search("GlobalProtect VPN tunnel error 4302 disconnect", top_k=2)
    assert results[0]["runbook"]["id"] == "RB-101"
    for key in ("rrf_score", "bm25_score", "dense_score", "rerank_score"):
        assert key in results[0]


def test_search_returns_distinct_runbooks(rag):
    results = rag.search("printer", top_k=5)
    ids = [r["runbook"]["id"] for r in results]
    assert len(ids) == len(set(ids)) == 5


def test_unknown_words_do_not_crash(rag):
    results = rag.search("qwertyuiop zzzzzz", top_k=3)
    assert len(results) == 3  # ties are returned in a fixed order


def test_search_is_repeatable(rag):
    q = "My laptop will not join the office wireless network"
    first = [r["runbook"]["id"] for r in rag.search(q)]
    second = [r["runbook"]["id"] for r in HybridRAGRetriever().search(q)]
    assert first == second


def test_bad_mode_is_rejected(rag):
    with pytest.raises(ValueError):
        rag.search("vpn", mode="magic")


def test_all_modes_run(rag):
    for mode in MODES:
        assert rag.search("password reset", top_k=3, mode=mode)


def test_held_out_benchmark_floor(rag):
    """
    A regression guard, not a quality claim: the default method must stay at or above
    the levels measured when this test was written (hit@3 0.83, MRR 0.80 on the
    30 held-out queries). A drop means something in retrieval broke.
    """
    res = rag.evaluate(TEST_QUERIES)
    assert res["hit_at_3"] >= 0.80
    assert res["mrr"] >= 0.75


def test_hybrid_is_not_worse_than_old_default_on_dev(rag):
    dev_new = rag.evaluate(DEV_QUERIES, mode="hybrid")
    dev_old = rag.evaluate(DEV_QUERIES, mode="hybrid_overlap")
    assert dev_new["hit_at_3"] >= dev_old["hit_at_3"]
