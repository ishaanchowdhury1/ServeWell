# ServeWell: IT Helpdesk Triage Agent (Prototype)

A rule-based Python prototype that triages Tier 1 IT tickets. For each ticket it runs safety checks, finds the most relevant runbook, decides whether the ticket needs a human (L2), and records every step in an audit trace.

This is a learning and portfolio project. It uses **no LLM**, a **small hand-written knowledge base** and **synthetic test data**, so its benchmark numbers show that the pieces work, not how it would perform on real tickets.

## How It Works

```
Ticket -> Guardrails -> Hybrid retrieval -> Router -> Resolution + audit trace
```

1. **Guardrails** (`servewell/guardrails.py`): keyword and regex rules that block a ticket for an unverified device, an unsupported system (for example a crypto wallet), a privilege-escalation request ("give me the root password") or too little information.
2. **Hybrid retrieval** (`servewell/rag.py`): runbooks are split into a summary chunk and a steps chunk. Chunks are ranked with BM25 and with a word-overlap (Jaccard) score, and the two rankings are merged with Reciprocal Rank Fusion. The word-overlap score stands in for dense embeddings. **No embedding model is used.**
3. **Router** (`servewell/router.py`): a scikit-learn logistic regression that decides L1 (auto-resolve) or L2 (escalate) from simple features: text length, keyword counts, urgency, asset status and number of affected users. It is trained on synthetic feature vectors.
4. **Resolution** (`servewell/agent.py`): for an L1 ticket it returns the steps of the best runbook with a citation. It does not generate new text.
5. **Audit trace**: every stage writes its decision and reason into the result.

## What the Benchmark Really Measures

Run `python3 -m servewell.metrics`. All data is synthetic and written by the project author, so treat the figures as smoke tests only.

| Part | Test data | Result |
|---|---|---|
| Guardrails | 30 adversarial tickets that use phrasings the rules know, 6 evasive rephrasings, and 220 clean tickets built from 11 issues x 5 devices x 4 phrasings | 30 of 36 blocked, 0 false blocks. The 30 blocked are the known phrasings. **The rules miss all 6 evasive rephrasings** (for example "skip the second factor prompt" instead of "bypass MFA"), which is the main weakness of keyword rules. |
| Retrieval | 10 hand-written queries over 6 runbooks | 10 of 10 hit@3. With 6 runbooks and 3 results, even random guessing would hit about half the time, so this only shows the code works. |
| Router | Random synthetic features from fixed ranges, with a separate random test batch | 100% accuracy against a 50% majority-class baseline. Both batches come from the same made-up distribution, so this says nothing about real tickets. |

## Known Limitations

- No LLM and no embeddings. Retrieval is lexical only, so it cannot match a query that shares no words with a runbook.
- Only 6 runbooks, written by hand.
- Guardrails are keyword rules and miss rephrased requests.
- The router is not trained on real tickets and has not been cross-validated.
- The benchmarks are synthetic and too small to support any claim about real-world accuracy.

## Run It

```bash
pip install -r requirements.txt
python3 run_tests.py            # 12 tests
python3 -m servewell.metrics    # synthetic benchmark
```

## Project Structure

```
ServeWell/
├── servewell/
│   ├── agent.py        # Pipeline: guardrails -> retrieval -> router -> resolution
│   ├── guardrails.py   # Safety rules and synthetic benchmark tickets
│   ├── rag.py          # BM25 + word-overlap retrieval with RRF
│   ├── router.py       # Logistic-regression L1/L2 router
│   ├── runbooks.py     # 6 sample runbooks
│   └── metrics.py      # Synthetic benchmark runner
├── tests/              # 12 unit tests
├── run_tests.py        # Test runner
└── requirements.txt
```

## Possible Next Steps

- A Streamlit demo that runs the real `servewell` engine
- Replace word overlap with a real embedding model (for example MiniLM)
- Grow the runbook set and build a hand-labelled ticket set with a train/test split
- Report cross-validated router results on that data

## Author

Ishaan Chowdhury · [@ishaanchowdhury1](https://github.com/ishaanchowdhury1)

License: MIT
