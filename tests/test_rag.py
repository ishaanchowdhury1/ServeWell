from servewell.rag import HybridRAGRetriever

def test_hybrid_rag_search():
    rag = HybridRAGRetriever()
    results = rag.search("GlobalProtect VPN tunnel error 4302 disconnect", top_k=2)
    assert len(results) > 0
    top_rb = results[0]["runbook"]
    assert top_rb["id"] == "RB-101"
    assert "rrf_score" in results[0]
    assert "bm25_score" in results[0]
    assert "dense_score" in results[0]

def test_rag_benchmark():
    rag = HybridRAGRetriever()
    metrics = rag.evaluate_retrieval_benchmark()
    assert metrics["hit_rate_at_3"] >= 0.90
    assert metrics["mrr"] >= 0.85
