"""
Hybrid retrieval over IT runbooks.

Three scorers are available, and they can be used alone or fused:

  bm25     Lexical BM25 ranking (document-frequency IDF, length normalisation).
  overlap  The original word-overlap (Jaccard) score. Kept for comparison.
  lsa      Latent Semantic Analysis: TF-IDF vectors reduced with a truncated SVD.
           This is a real (small) vector model learned from the runbooks, so it
           can link words that appear together, but it is NOT a neural embedding
           model. No pretrained model is downloaded.

Modes:
  "bm25", "overlap", "lsa"   one scorer
  "hybrid"                   BM25 + LSA, merged with Reciprocal Rank Fusion (RRF)
  "hybrid_overlap"           BM25 + word overlap, merged with RRF (the old default)

Ranking is done on chunks (each runbook has a summary chunk and a steps chunk),
then collapsed to one result per runbook.
"""

import math
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

from servewell.eval_data import DEV_QUERIES, TEST_QUERIES
from servewell.runbooks import RUNBOOKS_DATA
from servewell.runbooks_extra import EXTRA_RUNBOOKS

ALL_RUNBOOKS = RUNBOOKS_DATA + EXTRA_RUNBOOKS
MODES = ("bm25", "overlap", "lsa", "hybrid", "hybrid_overlap")


class HybridRAGRetriever:
    def __init__(self, runbooks: Optional[List[Dict[str, Any]]] = None,
                 mode: str = "hybrid", lsa_components: int = 40):
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        self.runbooks = runbooks if runbooks is not None else ALL_RUNBOOKS
        self.mode = mode
        self.chunks = self._build_structure_aware_chunks()
        self.chunk_tokens = [self._tokenize(c["content"]) for c in self.chunks]
        lengths = [len(t) for t in self.chunk_tokens]
        self.avg_chunk_len = sum(lengths) / len(lengths) if lengths else 1.0

        # Document frequency for BM25: in how many chunks does each word appear?
        self.doc_freq: Dict[str, int] = {}
        for tokens in self.chunk_tokens:
            for tok in set(tokens):
                self.doc_freq[tok] = self.doc_freq.get(tok, 0) + 1

        self._build_lsa(lsa_components)

    # ---------- preparation ----------

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"\w+", text.lower())

    def _build_structure_aware_chunks(self) -> List[Dict[str, Any]]:
        """
        Splits each runbook into two chunks: a summary chunk (title, category,
        keywords) and a steps chunk, so a query about symptoms and a query about
        fixes can match different parts of the same runbook.
        """
        chunks = []
        for rb in self.runbooks:
            chunks.append({
                "runbook_id": rb["id"],
                "chunk_type": "summary",
                "content": f"Title: {rb['title']}. Category: {rb['category']}. "
                           f"Keywords: {' '.join(rb['keywords'])}",
                "full_runbook": rb,
            })
            chunks.append({
                "runbook_id": rb["id"],
                "chunk_type": "steps",
                "content": f"Runbook {rb['id']} Resolution Steps: " + " ".join(rb["steps"]),
                "full_runbook": rb,
            })
        return chunks

    def _build_lsa(self, components: int) -> None:
        texts = [c["content"] for c in self.chunks]
        self.vectorizer = TfidfVectorizer(sublinear_tf=True, stop_words="english",
                                          ngram_range=(1, 2), min_df=1)
        tfidf = self.vectorizer.fit_transform(texts)
        n_comp = max(2, min(components, tfidf.shape[1] - 1, tfidf.shape[0] - 1))
        self.svd = TruncatedSVD(n_components=n_comp, random_state=0)
        self.chunk_vectors = self._unit_rows(self.svd.fit_transform(tfidf))

    @staticmethod
    def _unit_rows(matrix: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return matrix / norms

    # ---------- scorers (one score per chunk) ----------

    def _bm25_scores(self, query: str, k1: float = 1.5, b: float = 0.75) -> np.ndarray:
        q_tokens = set(self._tokenize(query))
        n_docs = len(self.chunks)
        scores = np.zeros(n_docs)
        for i, tokens in enumerate(self.chunk_tokens):
            if not tokens:
                continue
            doc_len = len(tokens)
            for tok in q_tokens:
                tf = tokens.count(tok)
                if tf == 0:
                    continue
                df = self.doc_freq.get(tok, 0)
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                denom = tf + k1 * (1 - b + b * (doc_len / self.avg_chunk_len))
                scores[i] += idf * (tf * (k1 + 1)) / denom
        return scores

    def _overlap_scores(self, query: str) -> np.ndarray:
        """The original word-overlap (Jaccard) score. Lexical, not semantic."""
        q = set(self._tokenize(query))
        scores = np.zeros(len(self.chunks))
        if not q:
            return scores
        for i, tokens in enumerate(self.chunk_tokens):
            c = set(tokens)
            if not c:
                continue
            jaccard = len(q & c) / len(q | c)
            boost = 0.3 if (q & c) else 0.0
            scores[i] = min(1.0, jaccard * 1.5 + boost)
        return scores

    def _lsa_scores(self, query: str) -> np.ndarray:
        vec = self.vectorizer.transform([query])
        if vec.nnz == 0:  # no query word is known to the model
            return np.zeros(len(self.chunks))
        q = self._unit_rows(self.svd.transform(vec))
        return (self.chunk_vectors @ q[0])

    # ---------- search ----------

    @staticmethod
    def _ranking(scores: np.ndarray) -> List[int]:
        # Stable sort so ties keep runbook order and results are repeatable.
        return list(np.argsort(-scores, kind="stable"))

    def search(self, query: str, top_k: int = 3, rrf_k: int = 60,
               mode: Optional[str] = None) -> List[Dict[str, Any]]:
        """Return the top_k distinct runbooks for a query."""
        mode = mode or self.mode
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")

        bm25 = self._bm25_scores(query)
        overlap = self._overlap_scores(query)
        lsa = self._lsa_scores(query)
        dense = overlap if mode in ("overlap", "hybrid_overlap") else lsa

        if mode == "bm25":
            rankings = [bm25]
        elif mode == "overlap":
            rankings = [overlap]
        elif mode == "lsa":
            rankings = [lsa]
        elif mode == "hybrid":
            rankings = [bm25, lsa]
        else:  # hybrid_overlap
            rankings = [bm25, overlap]

        fused = np.zeros(len(self.chunks))
        for scores in rankings:
            for rank, idx in enumerate(self._ranking(scores)):
                fused[idx] += 1.0 / (rrf_k + rank + 1)

        results, seen = [], set()
        for idx in self._ranking(fused):
            chunk = self.chunks[idx]
            if chunk["runbook_id"] in seen:
                continue
            seen.add(chunk["runbook_id"])
            # The combined score is for display. The order comes from RRF alone.
            combined = 0.5 * fused[idx] + 0.3 * max(0.0, dense[idx]) + 0.2 * (bm25[idx] / 10.0)
            results.append({
                "runbook": chunk["full_runbook"],
                "rrf_score": round(float(fused[idx]), 4),
                "bm25_score": round(float(bm25[idx]), 4),
                "dense_score": round(float(dense[idx]), 4),
                "rerank_score": round(float(combined), 4),
            })
            if len(results) == top_k:
                break
        return results

    # ---------- evaluation ----------

    def evaluate(self, queries: List[Tuple[str, str]], mode: Optional[str] = None) -> Dict[str, Any]:
        """Hit@1, Hit@3 and mean reciprocal rank (MRR) over (query, runbook_id) pairs."""
        hit1 = hit3 = 0
        rr_sum = 0.0
        misses = []
        for query, expected in queries:
            ids = [r["runbook"]["id"] for r in self.search(query, top_k=len(self.runbooks), mode=mode)]
            rank = ids.index(expected) + 1 if expected in ids else None
            if rank == 1:
                hit1 += 1
            if rank is not None and rank <= 3:
                hit3 += 1
            rr_sum += (1.0 / rank) if rank else 0.0
            if rank is None or rank > 3:
                misses.append({"query": query, "expected": expected, "got_top3": ids[:3]})
        n = len(queries)
        return {
            "queries": n,
            "hit_at_1": round(hit1 / n, 4),
            "hit_at_3": round(hit3 / n, 4),
            "mrr": round(rr_sum / n, 4),
            "misses": misses,
        }

    def compare_methods(self, queries: List[Tuple[str, str]]) -> Dict[str, Dict[str, Any]]:
        return {m: self.evaluate(queries, mode=m) for m in MODES}

    def evaluate_retrieval_benchmark(self) -> Dict[str, Any]:
        """
        Held-out TEST set (30 queries over 30 runbooks) with the default mode.
        Written by the project author, so it is a small synthetic benchmark.
        """
        res = self.evaluate(TEST_QUERIES)
        return {
            "total_queries": res["queries"],
            "hit_rate_at_3": res["hit_at_3"],
            "hit_rate_at_1": res["hit_at_1"],
            "mrr": res["mrr"],
        }
