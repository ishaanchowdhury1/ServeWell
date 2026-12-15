"""
Triage router: decides L1 (auto-resolvable) vs L2 (needs a human team).

The model is a logistic regression over a few simple ticket features.
It is trained on SYNTHETIC feature vectors (random numbers drawn from
hand-chosen ranges), not on real tickets, and it has not been cross-validated.
Its benchmark numbers only show that the code runs end to end.

If scikit-learn is not installed, a small NumPy model with hand-set weights
is used instead so the project still runs.
"""

from typing import Any, Dict

import numpy as np

try:
    from sklearn.linear_model import LogisticRegression
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


class FallbackLogisticRegression:
    """NumPy logistic model with hand-set (not learned) weights, used without scikit-learn."""

    def __init__(self):
        # Feature order: [length, l2_keywords, l1_keywords, urgency, asset_verified, impact]
        self.weights = np.array([0.45, 2.85, -2.40, 0.85, -1.20, 1.15])
        self.bias = -0.50

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        z = np.dot(X, self.weights) + self.bias
        p_l2 = 1.0 / (1.0 + np.exp(-z))
        p_l2 = np.clip(p_l2, 0.01, 0.99)
        return np.column_stack([1.0 - p_l2, p_l2])

    def predict(self, X: np.ndarray) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


class MLTriageRouter:
    def __init__(self):
        if HAS_SKLEARN:
            self.model = LogisticRegression(random_state=42, C=1.0)
            self._train_sklearn_model()
        else:
            self.model = FallbackLogisticRegression()
        self.is_trained = True

    def _extract_features(self, ticket: Dict[str, Any]) -> np.ndarray:
        title = ticket.get("title", "")
        desc = ticket.get("description", "")
        text = f"{title} {desc}".lower()

        feat_len = min(1.0, len(desc) / 400.0)

        l2_keywords = ["database", "deadlock", "memory leak", "heap dump", "oomkilled",
                       "kernel panic", "postgres", "pool exhaustion", "pod crash", "cluster"]
        feat_l2_count = sum(1 for kw in l2_keywords if kw in text)

        l1_keywords = ["password", "reset", "vpn", "sso", "login", "license",
                       "slack", "okta", "unlock", "access request"]
        feat_l1_count = sum(1 for kw in l1_keywords if kw in text)

        urgency_map = {"low": 1.0, "medium": 2.0, "high": 3.0, "critical": 4.0}
        feat_urgency = urgency_map.get(ticket.get("urgency", "medium").lower(), 2.0)

        asset_status = ticket.get("asset_status", "verified").lower()
        feat_asset_verified = 1.0 if asset_status == "verified" else 0.0

        impact_users = ticket.get("impacted_users", 1)
        feat_impact = min(5.0, float(impact_users) / 10.0)

        return np.array([[feat_len, feat_l2_count, feat_l1_count,
                          feat_urgency, feat_asset_verified, feat_impact]])

    def _train_sklearn_model(self):
        """Train on synthetic feature vectors (see the module docstring)."""
        rng = np.random.RandomState(42)
        X_data, y_data = [], []
        for _ in range(120):  # synthetic L1-like tickets
            X_data.append([rng.uniform(0.05, 0.3), 0, rng.randint(1, 4),
                           rng.choice([1.0, 2.0]), 1.0, 0.1])
            y_data.append(0)
        for _ in range(100):  # synthetic L2-like tickets
            X_data.append([rng.uniform(0.3, 1.0), rng.randint(1, 5), 0,
                           rng.choice([3.0, 4.0]), rng.choice([0.0, 1.0]), 2.0])
            y_data.append(1)
        self.model.fit(np.array(X_data), np.array(y_data))

    def route_ticket(self, ticket: Dict[str, Any]) -> Dict[str, Any]:
        X = self._extract_features(ticket)
        prob = self.model.predict_proba(X)[0]
        pred = self.model.predict(X)[0]

        l2_prob = float(prob[1])
        l1_prob = float(prob[0])
        decision = "L2_ESCALATION" if pred == 1 else "L1_AUTO_RESOLUTION"

        return {
            "decision": decision,
            "target_level": "L2" if pred == 1 else "L1",
            "l1_probability": round(l1_prob, 4),
            "l2_probability": round(l2_prob, 4),
            "confidence_score": round(max(l1_prob, l2_prob), 4),
            "reasoning": (f"Logistic regression predicted {decision} with "
                          f"{round(max(l1_prob, l2_prob) * 100, 1)}% probability "
                          f"from the ticket feature vector."),
        }

    def evaluate_model_performance(self) -> Dict[str, Any]:
        """Score the model on a separate batch of SYNTHETIC test vectors."""
        rng = np.random.RandomState(99)
        X_test, y_test = [], []
        for _ in range(50):
            X_test.append([rng.uniform(0.05, 0.3), 0, rng.randint(1, 3), 1.0, 1.0, 0.1])
            y_test.append(0)
        for _ in range(50):
            X_test.append([rng.uniform(0.3, 1.0), rng.randint(1, 4), 0, 3.0, 1.0, 1.0])
            y_test.append(1)

        X_t = np.array(X_test)
        y_t = np.array(y_test)
        preds = self.model.predict(X_t)

        acc = float(np.mean(preds == y_t))
        # Baseline = always predict the most common class
        baseline = float(max(np.mean(y_t == 0), np.mean(y_t == 1)))

        tp = int(np.sum((preds == 1) & (y_t == 1)))
        fp = int(np.sum((preds == 1) & (y_t == 0)))
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0

        return {
            "accuracy": round(acc, 4),
            "baseline_accuracy": round(baseline, 4),
            "escalation_precision": round(precision, 4),
            "model_type": ("scikit-learn LogisticRegression (synthetic data)"
                           if HAS_SKLEARN else "NumPy logistic model, hand-set weights"),
        }
