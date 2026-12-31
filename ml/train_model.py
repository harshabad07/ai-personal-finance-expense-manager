"""Train, compare, evaluate, and save NLP expense categorization pipelines.

Compares:
  - Logistic Regression
  - Multinomial Naive Bayes
  - Random Forest

Evaluation prevents data leakage by using a *group-aware stratified split* where
identical transaction descriptions never appear in both train and test sets.
A standard stratified 80/20 split is also logged for educational comparison.

Run directly:
    python -m ml.train_model
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

# Ensure project root is on sys.path when executed as a script
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.categorization import METRICS_PATH, MODEL_PATH, clean_text
from utils.constants import ASSETS_DIR, DATASET_PATH, MODELS_DIR


def build_candidate_pipelines() -> Dict[str, Pipeline]:
    """Construct complete TF-IDF + classifier pipelines."""
    def make_tfidf() -> TfidfVectorizer:
        return TfidfVectorizer(
            preprocessor=clean_text,
            ngram_range=(1, 2),
            max_features=4000,
            min_df=1,
            sublinear_tf=True,
        )

    return {
        "Logistic Regression": Pipeline([
            ("tfidf", make_tfidf()),
            ("clf", LogisticRegression(C=2.5, max_iter=1500, class_weight="balanced", random_state=42)),
        ]),
        "Multinomial Naive Bayes": Pipeline([
            ("tfidf", make_tfidf()),
            ("clf", MultinomialNB(alpha=0.25)),
        ]),
        "Random Forest": Pipeline([
            ("tfidf", make_tfidf()),
            ("clf", RandomForestClassifier(n_estimators=200, random_state=42, class_weight="balanced", n_jobs=-1)),
        ]),
    }


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray, labels: List[str]) -> Dict[str, Any]:
    """Compute accuracy, weighted/macro precision, recall, F1, and confusion matrix."""
    acc = accuracy_score(y_true, y_pred)
    p_w, r_w, f1_w, _ = precision_recall_fscore_support(y_true, y_pred, average="weighted", zero_division=0)
    p_m, r_m, f1_m, _ = precision_recall_fscore_support(y_true, y_pred, average="macro", zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    report = classification_report(y_true, y_pred, labels=labels, output_dict=True, zero_division=0)
    return {
        "accuracy": round(float(acc), 4),
        "precision_weighted": round(float(p_w), 4),
        "recall_weighted": round(float(r_w), 4),
        "f1_weighted": round(float(f1_w), 4),
        "precision_macro": round(float(p_m), 4),
        "recall_macro": round(float(r_m), 4),
        "f1_macro": round(float(f1_m), 4),
        "confusion_matrix": cm.tolist(),
        "per_class": {
            lbl: {
                "precision": round(float(report[lbl]["precision"]), 4),
                "recall": round(float(report[lbl]["recall"]), 4),
                "f1": round(float(report[lbl]["f1-score"]), 4),
                "support": int(report[lbl]["support"]),
            }
            for lbl in labels
        },
    }


def _plot_model_comparison(group_results: Dict[str, Dict[str, Any]], output_path: Path) -> None:
    models = list(group_results.keys())
    metrics_keys = [("accuracy", "Accuracy"), ("precision_macro", "Macro Precision"), ("recall_macro", "Macro Recall"), ("f1_macro", "Macro F1")]
    x = np.arange(len(models))
    width = 0.19

    fig, ax = plt.subplots(figsize=(9.5, 5), facecolor="#FFFFFF")
    palette = ["#0F2B46", "#1D466E", "#0E9F6E", "#14B8A6"]
    for i, (key, label) in enumerate(metrics_keys):
        vals = [group_results[m][key] * 100 for m in models]
        bars = ax.bar(x + (i - 1.5) * width, vals, width, label=label, color=palette[i])
        for b in bars:
            ax.text(
                b.get_x() + b.get_width() / 2,
                b.get_height() + 1.0,
                f"{b.get_height():.1f}%",
                ha="center",
                va="bottom",
                fontsize=7.5,
                color="#1A2533",
            )

    ax.set_xticks(x)
    ax.set_xticklabels(models, fontsize=10, fontweight="bold")
    ax.set_ylim(0, 112)
    ax.set_ylabel("Score (%)", fontsize=10)
    ax.set_title("Expense Categorization Model Comparison (Leak-Free Unseen Descriptions)", fontsize=12, fontweight="bold", color="#0F2B46", pad=12)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.10))
    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _plot_confusion_matrix(cm: List[List[int]], labels: List[str], best_name: str, output_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 8), facecolor="#FFFFFF")
    sns.heatmap(
        np.array(cm),
        annot=True,
        fmt="d",
        cmap="YlGnBu",
        xticklabels=labels,
        yticklabels=labels,
        linewidths=0.5,
        ax=ax,
    )
    ax.set_xlabel("Predicted Category", fontsize=10, fontweight="bold")
    ax.set_ylabel("Actual Category", fontsize=10, fontweight="bold")
    ax.set_title(f"Confusion Matrix — {best_name} (Unseen Description Test Set)", fontsize=12, fontweight="bold", color="#0F2B46", pad=12)
    plt.xticks(rotation=35, ha="right", fontsize=8.5)
    plt.yticks(rotation=0, fontsize=8.5)
    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def train_and_evaluate(dataset_path: Path = DATASET_PATH) -> Dict[str, Any]:
    """Run full leak-free evaluation, select best pipeline, save model & artifacts."""
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found at {dataset_path}. Run data/generate_dataset.py first.")

    df = pd.read_csv(dataset_path)
    exp_df = df[df["transaction_type"] == "Expense"].dropna(subset=["description", "category"]).copy()
    exp_df["text_desc_only"] = exp_df["description"].astype(str)
    exp_df["text_full"] = (exp_df["description"].astype(str) + " " + exp_df["merchant"].fillna("").astype(str)).str.strip()
    exp_df["desc_group"] = exp_df["description"].astype(str).apply(clean_text)

    labels = sorted(exp_df["category"].unique().tolist())

    # 1. Primary Leak-Free Split: GroupShuffleSplit by cleaned description
    # Guarantees ZERO identical descriptions appear in both train and test.
    # Evaluate on description-only text so the model cannot rely solely on exact merchant lookup.
    gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    g_train_idx, g_test_idx = next(gss.split(exp_df, exp_df["category"], groups=exp_df["desc_group"]))
    X_g_train = exp_df.iloc[g_train_idx]["text_desc_only"].values
    y_g_train = exp_df.iloc[g_train_idx]["category"].values
    X_g_test = exp_df.iloc[g_test_idx]["text_desc_only"].values
    y_g_test = exp_df.iloc[g_test_idx]["category"].values

    # 2. Secondary Reference Split: Standard Stratified 80/20 on full text (description + merchant)
    X_s_train, X_s_test, y_s_train, y_s_test = train_test_split(
        exp_df["text_full"].values,
        exp_df["category"].values,
        test_size=0.20,
        random_state=42,
        stratify=exp_df["category"].values,
    )

    group_results: Dict[str, Dict[str, Any]] = {}
    strat_results: Dict[str, Dict[str, Any]] = {}

    for name, pipeline in build_candidate_pipelines().items():
        # Leak-free unseen description evaluation
        pipeline.fit(X_g_train, y_g_train)
        g_preds = pipeline.predict(X_g_test)
        group_results[name] = evaluate_predictions(y_g_test, g_preds, labels)

    for name, pipeline in build_candidate_pipelines().items():
        # Standard stratified evaluation (reference)
        pipeline.fit(X_s_train, y_s_train)
        s_preds = pipeline.predict(X_s_test)
        strat_results[name] = evaluate_predictions(y_s_test, s_preds, labels)

    # Select best model strictly from leak-free macro F1 (tie-break: accuracy)
    best_model_name = max(
        group_results.keys(),
        key=lambda m: (group_results[m]["f1_macro"], group_results[m]["accuracy"]),
    )

    # Fit final production pipeline on ALL expense records (description + merchant)
    final_pipelines = build_candidate_pipelines()
    best_pipeline = final_pipelines[best_model_name]
    best_pipeline.fit(exp_df["text_full"].values, exp_df["category"].values)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, MODEL_PATH)

    # Generate diagnostic charts
    _plot_model_comparison(group_results, ASSETS_DIR / "model_comparison.png")
    _plot_confusion_matrix(
        group_results[best_model_name]["confusion_matrix"],
        labels,
        best_model_name,
        ASSETS_DIR / "confusion_matrix.png",
    )

    metrics_payload: Dict[str, Any] = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_path": str(dataset_path.name),
        "total_expense_rows": int(len(exp_df)),
        "unique_descriptions": int(exp_df["desc_group"].nunique()),
        "group_split_train_size": int(len(g_train_idx)),
        "group_split_test_size": int(len(g_test_idx)),
        "stratified_split_train_size": int(len(X_s_train)),
        "stratified_split_test_size": int(len(X_s_test)),
        "labels": labels,
        "best_model": best_model_name,
        "selection_criterion": "Macro F1-score on leak-free unseen-description GroupShuffleSplit",
        "leak_free_results": group_results,
        "stratified_reference_results": strat_results,
    }

    with METRICS_PATH.open("w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    return metrics_payload


if __name__ == "__main__":
    results = train_and_evaluate()
    print(f"Trained on {results['total_expense_rows']:,} expense transactions "
          f"({results['unique_descriptions']} unique cleaned descriptions).")
    print(f"\nBest Model (leak-free unseen descriptions): {results['best_model']}")
    print("\n--- Leak-Free Evaluation (GroupShuffleSplit, description-only) ---")
    for name, m in results["leak_free_results"].items():
        print(
            f"{name:25s} | Acc: {m['accuracy']*100:5.2f}% | "
            f"Prec(M): {m['precision_macro']*100:5.2f}% | "
            f"Rec(M): {m['recall_macro']*100:5.2f}% | "
            f"F1(M): {m['f1_macro']*100:5.2f}%"
        )
    print("\n--- Stratified Reference Split (description + merchant) ---")
    for name, m in results["stratified_reference_results"].items():
        print(
            f"{name:25s} | Acc: {m['accuracy']*100:5.2f}% | "
            f"F1(W): {m['f1_weighted']*100:5.2f}% | "
            f"F1(M): {m['f1_macro']*100:5.2f}%"
        )
    print(f"\nSaved pipeline -> {MODEL_PATH}")
    print(f"Saved metrics  -> {METRICS_PATH}")
