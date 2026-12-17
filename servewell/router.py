"""
Triage router: decides L1 (auto-resolvable) vs L2 (needs a human team).

Two candidate models are trained, and the one with the better cross-validation
score on the training tickets is used:

  keywords  Logistic regression over six hand-made features (keyword counts,
            urgency, asset status, impact). This is the original router.
  text      Logistic regression over TF-IDF of the ticket text plus urgency,
            impacted users and asset status.

There are no real tickets in this project. Both models are trained on synthetic
tickets from servewell/ticket_data.py, and tested on a separate set that uses
phrasings the models never saw in training. The labels carry 8% random noise, so
a perfect score is impossible. The scores show how well a model learns the
written labelling policy from this kind of text. They are not real-world accuracy.
"""

import math
from functools import lru_cache
from typing import Any, Dict, List

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler

from servewell.ticket_data import generate_tickets

L2_KEYWORDS = ["database", "deadlock", "memory leak", "heap dump", "oomkilled",
               "kernel panic", "postgres", "pool exhaustion", "pod crash", "cluster"]
L1_KEYWORDS = ["password", "reset", "vpn", "sso", "login", "license",
               "slack", "okta", "unlock", "access request"]
URGENCY_MAP = {"low": 1.0, "medium": 2.0, "high": 3.0, "critical": 4.0}

KEYWORD_FEATURE_NAMES = ["description length", "L2 keywords", "L1 keywords",
                         "urgency", "asset verified", "impacted users"]
NUMERIC_FEATURE_NAMES = ["urgency", "log impacted users", "asset verified"]

TRAIN_SIZE, TRAIN_SEED = 800, 1
TEST_SIZE, TEST_SEED = 400, 2
CV_FOLDS = 5


def _text(ticket: Dict[str, Any]) -> str:
    return f"{ticket.get('title', '')} {ticket.get('description', '')}"


def keyword_features(ticket: Dict[str, Any]) -> np.ndarray:
    """The six hand-made features (one row)."""
    text = _text(ticket).lower()
    feat_len = min(1.0, len(ticket.get("description", "")) / 400.0)
    feat_l2 = sum(1 for kw in L2_KEYWORDS if kw in text)
    feat_l1 = sum(1 for kw in L1_KEYWORDS if kw in text)
    feat_urgency = URGENCY_MAP.get(str(ticket.get("urgency", "medium")).lower(), 2.0)
    feat_asset = 1.0 if str(ticket.get("asset_status", "verified")).lower() == "verified" else 0.0
    feat_impact = min(5.0, float(ticket.get("impacted_users", 1)) / 10.0)
    return np.array([[feat_len, feat_l2, feat_l1, feat_urgency, feat_asset, feat_impact]])


def numeric_features(ticket: Dict[str, Any]) -> List[float]:
    urgency = URGENCY_MAP.get(str(ticket.get("urgency", "medium")).lower(), 2.0)
    users = math.log1p(max(0, int(ticket.get("impacted_users", 1))))
    asset = 1.0 if str(ticket.get("asset_status", "verified")).lower() == "verified" else 0.0
    return [urgency, users, asset]


class KeywordModel:
    name = "keywords"
    description = "logistic regression on 6 hand-made features"

    def fit(self, tickets: List[Dict[str, Any]], y: np.ndarray) -> "KeywordModel":
        self.clf = LogisticRegression(C=1.0, max_iter=1000, random_state=42)
        self.clf.fit(self._matrix(tickets), y)
        return self

    @staticmethod
    def _matrix(tickets):
        return np.vstack([keyword_features(t) for t in tickets])

    def predict_proba(self, tickets) -> np.ndarray:
        return self.clf.predict_proba(self._matrix(tickets))

    def top_signals(self, ticket, k: int = 3) -> List[str]:
        x = keyword_features(ticket)[0]
        contrib = x * self.clf.coef_[0]
        order = np.argsort(-np.abs(contrib))[:k]
        return [f"{KEYWORD_FEATURE_NAMES[i]} ({contrib[i]:+.2f})" for i in order if contrib[i] != 0]


class TextModel:
    name = "text"
    description = "logistic regression on TF-IDF text plus urgency, users and asset status"

    def fit(self, tickets: List[Dict[str, Any]], y: np.ndarray) -> "TextModel":
        self.vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, stop_words="english")
        tfidf = self.vec.fit_transform([_text(t) for t in tickets])
        numeric = np.array([numeric_features(t) for t in tickets])
        self.scaler = StandardScaler().fit(numeric)
        X = hstack([tfidf, csr_matrix(self.scaler.transform(numeric))]).tocsr()
        self.clf = LogisticRegression(C=1.0, max_iter=1000, random_state=42)
        self.clf.fit(X, y)
        self.feature_names = list(self.vec.get_feature_names_out()) + NUMERIC_FEATURE_NAMES
        return self

    def _matrix(self, tickets):
        tfidf = self.vec.transform([_text(t) for t in tickets])
        numeric = np.array([numeric_features(t) for t in tickets])
        return hstack([tfidf, csr_matrix(self.scaler.transform(numeric))]).tocsr()

    def predict_proba(self, tickets) -> np.ndarray:
        return self.clf.predict_proba(self._matrix(tickets))

    def top_signals(self, ticket, k: int = 3) -> List[str]:
        row = self._matrix([ticket]).toarray()[0]
        contrib = row * self.clf.coef_[0]
        order = np.argsort(-np.abs(contrib))[:k]
        return [f"{self.feature_names[i]} ({contrib[i]:+.2f})" for i in order if contrib[i] != 0]


MODEL_CLASSES = (KeywordModel, TextModel)


def _scores(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    tp = int(np.sum((y_pred == 1) & (y_true == 1)))
    fp = int(np.sum((y_pred == 1) & (y_true == 0)))
    fn = int(np.sum((y_pred == 0) & (y_true == 1)))
    return {
        "accuracy": float(np.mean(y_pred == y_true)),
        "escalation_precision": tp / (tp + fp) if (tp + fp) else 0.0,
        "escalation_recall": tp / (tp + fn) if (tp + fn) else 0.0,
    }


def _cross_validate(model_cls, tickets, y) -> Dict[str, float]:
    folds = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=0)
    accs = []
    for train_idx, val_idx in folds.split(np.zeros(len(y)), y):
        model = model_cls().fit([tickets[i] for i in train_idx], y[train_idx])
        pred = (model.predict_proba([tickets[i] for i in val_idx])[:, 1] >= 0.5).astype(int)
        accs.append(float(np.mean(pred == y[val_idx])))
    return {"mean": float(np.mean(accs)), "std": float(np.std(accs))}


@lru_cache(maxsize=1)
def _trained():
    """Train both models once, compare them, and keep everything the report needs."""
    train = generate_tickets(TRAIN_SIZE, TRAIN_SEED, split="train")
    test = generate_tickets(TEST_SIZE, TEST_SEED, split="test")
    y_train = np.array([t["label"] for t in train])
    y_test = np.array([t["label"] for t in test])

    cv, models, test_scores = {}, {}, {}
    for cls in MODEL_CLASSES:
        cv[cls.name] = _cross_validate(cls, train, y_train)
        model = cls().fit(train, y_train)
        models[cls.name] = model
        pred = (model.predict_proba(test)[:, 1] >= 0.5).astype(int)
        test_scores[cls.name] = _scores(y_test, pred)

    # Choose by cross-validation on the training tickets only. Ties go to the simpler model.
    selected = max(MODEL_CLASSES[::-1], key=lambda c: cv[c.name]["mean"]).name
    if abs(cv["keywords"]["mean"] - cv["text"]["mean"]) < 1e-9:
        selected = "keywords"

    baseline = float(max(np.mean(y_test == 0), np.mean(y_test == 1)))
    return {
        "models": models, "selected": selected, "cv": cv, "test": test_scores,
        "baseline": baseline,
        "n_train": len(train), "n_test": len(test),
        "test_l2_share": float(np.mean(y_test == 1)),
    }


class MLTriageRouter:
    def __init__(self):
        state = _trained()
        self.selected = state["selected"]
        self.model = state["models"][self.selected]
        self.is_trained = True

    def _extract_features(self, ticket: Dict[str, Any]) -> np.ndarray:
        """The six hand-made features (kept for the keyword model and for tests)."""
        return keyword_features(ticket)

    def route_ticket(self, ticket: Dict[str, Any]) -> Dict[str, Any]:
        prob = self.model.predict_proba([ticket])[0]
        l1_prob, l2_prob = float(prob[0]), float(prob[1])
        pred = 1 if l2_prob >= 0.5 else 0
        decision = "L2_ESCALATION" if pred == 1 else "L1_AUTO_RESOLUTION"
        confidence = max(l1_prob, l2_prob)
        signals = self.model.top_signals(ticket)

        reasoning = (f"Logistic regression ({self.model.name} features) predicted {decision} "
                     f"with {round(confidence * 100, 1)}% probability.")
        if signals:
            reasoning += " Strongest signals: " + ", ".join(signals) + "."
        return {
            "decision": decision,
            "target_level": "L2" if pred == 1 else "L1",
            "l1_probability": round(l1_prob, 4),
            "l2_probability": round(l2_prob, 4),
            "confidence_score": round(confidence, 4),
            "model_used": self.model.name,
            "top_signals": signals,
            "reasoning": reasoning,
        }

    def evaluate_model_performance(self) -> Dict[str, Any]:
        """
        Scores on SYNTHETIC tickets: cross-validation on the training tickets, and a
        held-out test set whose phrasings were never seen in training.
        """
        s = _trained()
        chosen = s["test"][self.selected]
        return {
            "accuracy": round(chosen["accuracy"], 4),
            "baseline_accuracy": round(s["baseline"], 4),
            "escalation_precision": round(chosen["escalation_precision"], 4),
            "escalation_recall": round(chosen["escalation_recall"], 4),
            "selected_model": self.selected,
            "model_type": f"scikit-learn LogisticRegression, {self.model.description} (synthetic data)",
            "cv": {k: {m: round(v, 4) for m, v in d.items()} for k, d in s["cv"].items()},
            "test": {k: {m: round(v, 4) for m, v in d.items()} for k, d in s["test"].items()},
            "n_train": s["n_train"],
            "n_test": s["n_test"],
            "test_l2_share": round(s["test_l2_share"], 4),
        }
