"""
Hybrid retrieval over IT runbooks: BM25 + a word-overlap score, merged with
Reciprocal Rank Fusion (RRF) and a simple feature reranker.

Note: there are no embeddings here. The "dense" score is a word-overlap
(Jaccard) measure kept under that name for the result keys. Replacing it with a
real embedding model (for example MiniLM) is a planned improvement.
"""

import math
import re
from typing import List, Dict, Any, Tuple
from servewell.runbooks import RUNBOOKS_DATA

class HybridRAGRetriever:
    def __init__(self, runbooks: List[Dict[str, Any]] = None):
        self.runbooks = runbooks if runbooks is not None else RUNBOOKS_DATA
        self.chunks = self._build_structure_aware_chunks()
        lengths = [len(self._tokenize(c["content"])) for c in self.chunks]
        self.avg_chunk_len = sum(lengths) / len(lengths) if lengths else 1.0

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r'\w+', text.lower())

    def _build_structure_aware_chunks(self) -> List[Dict[str, Any]]:
        """
        Splits each runbook into two chunks: a summary chunk (title, category, keywords)
        and a steps chunk, so a query about symptoms and a query about fixes can match
        different parts of the same runbook.
        """
        chunks = []
        for rb in self.runbooks:
            # Full summary chunk
            chunks.append({
                "runbook_id": rb["id"],
                "chunk_type": "summary",
                "title": rb["title"],
                "category": rb["category"],
                "content": f"Title: {rb['title']}. Category: {rb['category']}. Keywords: {' '.join(rb['keywords'])}",
                "full_runbook": rb
            })
            # Resolution steps chunk
            chunks.append({
                "runbook_id": rb["id"],
                "chunk_type": "steps",
                "title": rb["title"],
                "category": rb["category"],
                "content": f"Runbook {rb['id']} Resolution Steps: " + " ".join(rb["steps"]),
                "full_runbook": rb
            })
        return chunks

    def _bm25_score(self, query_tokens: List[str], chunk_tokens: List[str], k1: float = 1.5, b: float = 0.75) -> float:
        """BM25 Lexical Matching Score"""
        if not chunk_tokens:
            return 0.0
        doc_len = len(chunk_tokens)
        avg_len = self.avg_chunk_len
        score = 0.0
        for token in set(query_tokens):
            tf = chunk_tokens.count(token)
            if tf > 0:
                # Term frequency weighting with length normalization
                idf = math.log(1.0 + (len(self.chunks) + 0.5) / (1.0 + tf))
                num = tf * (k1 + 1)
                denom = tf + k1 * (1 - b + b * (doc_len / avg_len))
                score += idf * (num / denom)
        return score

    def _dense_score(self, query: str, chunk_text: str) -> float:
        """
        Word-overlap score (Jaccard plus a small boost). This is lexical, not an
        embedding similarity.
        """
        q_tokens = set(self._tokenize(query))
        c_tokens = set(self._tokenize(chunk_text))
        if not q_tokens or not c_tokens:
            return 0.0
        intersection = q_tokens.intersection(c_tokens)
        union = q_tokens.union(c_tokens)
        jaccard = len(intersection) / len(union) if union else 0.0
        # Small boost when any query word appears in the chunk
        semantic_boost = 0.3 if any(t in chunk_text.lower() for t in q_tokens) else 0.0
        return min(1.0, jaccard * 1.5 + semantic_boost)

    def search(self, query: str, top_k: int = 3, rrf_k: int = 60) -> List[Dict[str, Any]]:
        """
        Combine the BM25 ranking and the word-overlap ranking with Reciprocal Rank
        Fusion (RRF), then rerank. Returns the top_k distinct runbooks.
        """
        query_tokens = self._tokenize(query)

        # 1. Rank by BM25
        bm25_scores = []
        for idx, chunk in enumerate(self.chunks):
            chunk_tokens = self._tokenize(chunk["content"])
            s = self._bm25_score(query_tokens, chunk_tokens)
            bm25_scores.append((idx, s))
        bm25_ranked = sorted(bm25_scores, key=lambda x: x[1], reverse=True)

        # 2. Rank by word-overlap score
        dense_scores = []
        for idx, chunk in enumerate(self.chunks):
            s = self._dense_score(query, chunk["content"])
            dense_scores.append((idx, s))
        dense_ranked = sorted(dense_scores, key=lambda x: x[1], reverse=True)

        # 3. Reciprocal Rank Fusion (RRF)
        rrf_map: Dict[int, float] = {}
        for rank, (idx, _) in enumerate(bm25_ranked):
            rrf_map[idx] = rrf_map.get(idx, 0.0) + 1.0 / (rrf_k + rank + 1)
        for rank, (idx, _) in enumerate(dense_ranked):
            rrf_map[idx] = rrf_map.get(idx, 0.0) + 1.0 / (rrf_k + rank + 1)

        # Deduplicate by runbook ID and rerank
        seen_runbooks = set()
        reranked_results = []

        sorted_rrf = sorted(rrf_map.items(), key=lambda x: x[1], reverse=True)
        for idx, rrf_score in sorted_rrf:
            chunk = self.chunks[idx]
            rb_id = chunk["runbook_id"]
            if rb_id not in seen_runbooks:
                seen_runbooks.add(rb_id)
                bm25_val = next(s for i, s in bm25_scores if i == idx)
                dense_val = next(s for i, s in dense_scores if i == idx)
                
                # Rerank score: weighted mix of RRF, word overlap and BM25
                rerank_score = 0.5 * rrf_score + 0.3 * dense_val + 0.2 * (bm25_val / 10.0)

                reranked_results.append({
                    "runbook": chunk["full_runbook"],
                    "rrf_score": round(rrf_score, 4),
                    "bm25_score": round(bm25_val, 4),
                    "dense_score": round(dense_val, 4),
                    "rerank_score": round(rerank_score, 4)
                })

        return reranked_results[:top_k]

    def evaluate_retrieval_benchmark(self) -> Dict[str, Any]:
        """
        Hit@3 and Mean Reciprocal Rank (MRR) over 10 hand-written queries against the
        6 sample runbooks. The set is tiny and written by the project author, so this
        is a smoke test, not a measure of real retrieval quality.
        """
        test_cases = [
            ("VPN tunnel disconnects with code 4302 on GlobalProtect", "RB-101"),
            ("Locked out of Okta SSO active directory account", "RB-102"),
            ("Postgres database query connection pool timeout deadlock 504", "RB-103"),
            ("Kubernetes microservice container OOMKilled exit code 137 memory leak", "RB-104"),
            ("Unverified asset MAC address quarantine security alert", "RB-105"),
            ("Request for Slack Pro and Jira license allocation", "RB-106"),
            ("Cannot authenticate with Duo push notification for corporate VPN", "RB-101"),
            ("Active directory password expired needs reset", "RB-102"),
            ("High memory utilization in docker container cluster", "RB-104"),
            ("Database max connections reached slowing queries down", "RB-103"),
        ]

        hits_at_3 = 0
        reciprocal_ranks = []

        for query, expected_id in test_cases:
            results = self.search(query, top_k=3)
            retrieved_ids = [r["runbook"]["id"] for r in results]
            
            if expected_id in retrieved_ids:
                hits_at_3 += 1
                rank = retrieved_ids.index(expected_id) + 1
                reciprocal_ranks.append(1.0 / rank)
            else:
                reciprocal_ranks.append(0.0)

        hit_rate = hits_at_3 / len(test_cases)
        mrr = sum(reciprocal_ranks) / len(reciprocal_ranks)

        return {
            "total_queries": len(test_cases),
            "hit_at_3": hits_at_3,
            "hit_rate_at_3": round(hit_rate, 4),
            "mrr": round(mrr, 4)
        }
