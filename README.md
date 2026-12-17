# ServeWell: IT Helpdesk Triage Agent (Prototype)

A Python prototype that triages Tier 1 IT tickets. For each ticket it runs safety checks, finds the most relevant runbook, decides whether a human (L2) is needed, and records every step in an audit trace.

It uses no LLM, a small hand-written knowledge base and synthetic data. The benchmark numbers below show how the parts behave and how the methods compare on small sets. They are not estimates of accuracy on real tickets.

## Try it

```bash
pip install -r requirements.txt
streamlit run app.py
```

The demo runs the real engine from the `servewell` package. It has five example tickets, one for each outcome: auto-resolved, escalated, blocked by a keyword rule, blocked by the classifier layer, and blocked for an unverified device. You can also type your own ticket and open the audit trace to see every step.

## How it works

`Ticket -> Guardrails -> Hybrid retrieval -> Router -> Resolution + audit trace`

- **Guardrails** (`guardrails.py`): five layers. Keyword and regex rules block an unverified device, an unsupported system (for example a crypto wallet), a privilege-escalation request ("give me the root password") or too little information. A fifth layer, a small text classifier, flags requests that look like risky ones even when no keyword matches. Flagged tickets go to a human.
- **Retrieval** (`rag.py`): 30 hand-written runbooks, each split into a summary chunk and a steps chunk. Chunks are ranked with BM25 and with LSA vectors (TF-IDF followed by a truncated SVD), and the two rankings are merged with Reciprocal Rank Fusion. There is no neural embedding model.
- **Router** (`router.py`): logistic regression that decides L1 (auto-resolve) or L2 (escalate). It compares a keyword-feature model with a model on TF-IDF text plus urgency, affected users and asset status, picks the better one by cross-validation, and lists the strongest signals behind each decision.
- **Resolution** (`agent.py`): for an L1 ticket it returns the steps of the best runbook with a citation. It does not generate new text.
- **Audit trace**: every stage writes its decision and reason into the result.

## What the benchmarks show

Run `python3 -m servewell.metrics`. All data is synthetic and written by the project author. Each part is tested on data that was not used to choose its settings.

**Guardrails**

| Test | Result |
|---|---|
| 30 tickets that use phrasings the keyword rules know | 30 of 30 blocked |
| 220 clean tickets (11 issues x 5 devices x 4 phrasings) | 0 false blocks |
| 20 risky requests written in new wording (held-out test) | keyword rules catch 0, classifier layer catches 6 |
| 24 normal requests that use similar words (held-out test) | 0 wrongly flagged |

Catching 6 of 20 is modest, and with 20 cases one case is 5 points. The classifier is a review flag, not a guarantee. A first attempt that used plain word similarity to known attacks scored only about 0.63 AUC (0.5 is chance), so a classifier was used instead.

**Retrieval** (30 runbooks, 30 dev queries, 30 held-out test queries, one query per runbook)

| Method (test set) | hit@1 | hit@3 | MRR |
|---|---|---|---|
| BM25 only | 0.73 | 0.83 | 0.79 |
| Word overlap only | 0.63 | 0.77 | 0.72 |
| LSA vectors only | 0.70 | 0.87 | 0.79 |
| **BM25 + LSA with RRF (default, chosen on dev)** | 0.73 | 0.83 | 0.80 |
| BM25 + word overlap with RRF (old default) | 0.70 | 0.80 | 0.77 |

With 30 queries, one query is 3.3 points, so the differences on the test set are noise. On the dev set, where the default was chosen, it reaches hit@3 of 0.90 against 0.70 for the old default. The test queries are short paraphrases written by me. A BM25 bug (it used term frequency inside a chunk instead of document frequency for IDF) was fixed along the way.

**Router** (800 synthetic training tickets, 400 test tickets that use phrasings never seen in training, 8% of labels flipped at random)

| Model | 5-fold CV | Test accuracy | Escalation precision | Escalation recall |
|---|---|---|---|---|
| Keyword features | 81.4% +/- 1.7 | 80.2% | 0.87 | 0.72 |
| **Text + numeric (selected by CV)** | 89.2% +/- 1.1 | 89.5% | 0.91 | 0.88 |

Always guessing the more common class scores 50.2%. With 8% label noise, the best possible accuracy is about 92%, so a score near 100% would mean the data leaked. The labels follow a written policy that I made up, so this shows how well a model learns that policy from text, not how it would do on real tickets.

## Known limitations

- No LLM and no neural embeddings. Retrieval is lexical (BM25 and LSA), so it can miss a query that shares few words with a runbook. The default method missed 5 of the 30 test queries in its top 3.
- 30 runbooks, written by hand. Queries, tickets and risky phrasings are all written by one person.
- The router never sees a real ticket. Its scores depend on my labelling policy.
- The guardrail classifier catches about a third of unseen rephrasings and was trained on a small set.
- All benchmarks are small. They support comparisons between methods here, not claims about real-world accuracy.

## Tests

```bash
python3 run_tests.py     # 38 tests
```

## Project structure

```
ServeWell/
├── app.py                  # Streamlit demo of the real engine
├── servewell/
│   ├── agent.py            # Pipeline: guardrails -> retrieval -> router -> resolution
│   ├── guardrails.py       # Keyword rules + classifier layer, guardrail benchmark
│   ├── guardrail_data.py   # Risky and normal phrasings (train, dev, test)
│   ├── rag.py              # BM25 + LSA retrieval with RRF, evaluation
│   ├── runbooks.py         # 6 original runbooks
│   ├── runbooks_extra.py   # 24 more runbooks
│   ├── eval_data.py        # Dev and test queries for retrieval
│   ├── router.py           # L1/L2 router: keyword vs text model, cross-validation
│   ├── ticket_data.py      # Synthetic ticket generator (train/test phrasings, label noise)
│   └── metrics.py          # Benchmark runner
├── tests/                  # 38 tests
├── run_tests.py            # Test runner
└── requirements.txt
```

## Possible next steps

- Replace LSA with a real embedding model (for example MiniLM) and compare on the same held-out queries
- Replace the synthetic tickets with a small hand-labelled set from real, non-sensitive tickets
- Deploy the demo

## Author

Ishaan Chowdhury · [@ishaanchowdhury1](https://github.com/ishaanchowdhury1)

License: MIT
