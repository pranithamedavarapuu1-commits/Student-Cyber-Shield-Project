"""Reproducible ML training script for Student Cyber Shield.

Trains:
1. Fake Job & Internship Detector (TF-IDF + LogisticRegression / RandomForest)
2. UPI & Payment Scam Detector (TF-IDF + LogisticRegression / RandomForest)

Outputs:
- backend/app/ml/artifacts/job_scam_model.joblib
- backend/app/ml/artifacts/upi_scam_model.joblib
- ml-datasets/model_evaluation_report.json
- backend/app/ml/artifacts/evaluation_report.json
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DATASETS_DIR = PROJECT_ROOT / "ml-datasets"
ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"


def _evaluate_candidates(
    X_train: pd.Series,
    X_test: pd.Series,
    y_train: pd.Series,
    y_test: pd.Series,
) -> Tuple[str, Pipeline, Dict[str, Any]]:
    candidates = {
        "TF-IDF + LogisticRegression": Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        ngram_range=(1, 2),
                        max_features=4000,
                        sublinear_tf=True,
                    ),
                ),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1000,
                        class_weight="balanced",
                        C=2.0,
                        random_state=42,
                    ),
                ),
            ]
        ),
        "TF-IDF + RandomForest": Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        ngram_range=(1, 2),
                        max_features=4000,
                        sublinear_tf=True,
                    ),
                ),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=200,
                        class_weight="balanced",
                        random_state=42,
                    ),
                ),
            ]
        ),
    }

    best_name = ""
    best_pipeline: Pipeline | None = None
    best_f1 = -1.0
    comparison: Dict[str, Any] = {}

    for name, pipeline in candidates.items():
        pipeline.fit(X_train, y_train)
        preds = pipeline.predict(X_test)
        acc = float(accuracy_score(y_test, preds))
        prec = float(precision_score(y_test, preds, average="macro", zero_division=0))
        rec = float(recall_score(y_test, preds, average="macro", zero_division=0))
        f1 = float(f1_score(y_test, preds, average="macro", zero_division=0))
        labels = sorted(list(set(y_train) | set(y_test)))
        cm = confusion_matrix(y_test, preds, labels=labels).tolist()
        cls_rep = classification_report(y_test, preds, output_dict=True, zero_division=0)

        comparison[name] = {
            "accuracy": round(acc, 4),
            "macro_precision": round(prec, 4),
            "macro_recall": round(rec, 4),
            "macro_f1": round(f1, 4),
            "labels": labels,
            "confusion_matrix": cm,
            "classification_report": cls_rep,
        }
        if f1 > best_f1:
            best_f1 = f1
            best_name = name
            best_pipeline = pipeline

    assert best_pipeline is not None
    # Refit winning architecture on full dataset for deployment inference,
    # while keeping honest holdout metrics from the train/test evaluation.
    full_X = pd.concat([X_train, X_test], ignore_index=True)
    full_y = pd.concat([y_train, y_test], ignore_index=True)
    best_pipeline.fit(full_X, full_y)

    return best_name, best_pipeline, comparison


def train_all() -> Dict[str, Any]:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Job & Internship Scam Model
    job_df = pd.read_csv(DATASETS_DIR / "job_scam_dataset.csv").dropna()
    X_job_train, X_job_test, y_job_train, y_job_test = train_test_split(
        job_df["text"],
        job_df["label"],
        test_size=0.25,
        stratify=job_df["label"],
        random_state=42,
    )
    job_model_name, job_pipeline, job_metrics = _evaluate_candidates(
        X_job_train, X_job_test, y_job_train, y_job_test
    )
    joblib.dump(
        {
            "model_name": job_model_name,
            "pipeline": job_pipeline,
            "classes": list(job_pipeline.classes_),
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "dataset_rows": int(len(job_df)),
        },
        ARTIFACTS_DIR / "job_scam_model.joblib",
    )

    # 2. UPI & Payment Scam Model
    upi_df = pd.read_csv(DATASETS_DIR / "upi_scam_dataset.csv").dropna()
    X_upi_train, X_upi_test, y_upi_train, y_upi_test = train_test_split(
        upi_df["text"],
        upi_df["label"],
        test_size=0.25,
        stratify=upi_df["label"],
        random_state=42,
    )
    upi_model_name, upi_pipeline, upi_metrics = _evaluate_candidates(
        X_upi_train, X_upi_test, y_upi_train, y_upi_test
    )
    joblib.dump(
        {
            "model_name": upi_model_name,
            "pipeline": upi_pipeline,
            "classes": list(upi_pipeline.classes_),
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "dataset_rows": int(len(upi_df)),
        },
        ARTIFACTS_DIR / "upi_scam_model.joblib",
    )

    report: Dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "note": (
            "Metrics are computed on a stratified 75/25 holdout split of the curated "
            "Student Cyber Shield training dataset. They reflect benchmark performance on "
            "the labelled sample corpus, not real-world population accuracy."
        ),
        "job_scam_detector": {
            "dataset_file": "ml-datasets/job_scam_dataset.csv",
            "total_samples": int(len(job_df)),
            "train_samples": int(len(X_job_train)),
            "test_samples": int(len(X_job_test)),
            "class_distribution": {
                str(k): int(v) for k, v in job_df["label"].value_counts().items()
            },
            "selected_model": job_model_name,
            "candidate_evaluations": job_metrics,
        },
        "upi_scam_detector": {
            "dataset_file": "ml-datasets/upi_scam_dataset.csv",
            "total_samples": int(len(upi_df)),
            "train_samples": int(len(X_upi_train)),
            "test_samples": int(len(X_upi_test)),
            "class_distribution": {
                str(k): int(v) for k, v in upi_df["label"].value_counts().items()
            },
            "selected_model": upi_model_name,
            "candidate_evaluations": upi_metrics,
        },
    }

    for out_path in (
        DATASETS_DIR / "model_evaluation_report.json",
        ARTIFACTS_DIR / "evaluation_report.json",
    ):
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return report


if __name__ == "__main__":
    result = train_all()
    print(
        f"Trained job model: {result['job_scam_detector']['selected_model']} "
        f"(test macro F1: {result['job_scam_detector']['candidate_evaluations'][result['job_scam_detector']['selected_model']]['macro_f1']})"
    )
    print(
        f"Trained UPI model: {result['upi_scam_detector']['selected_model']} "
        f"(test macro F1: {result['upi_scam_detector']['candidate_evaluations'][result['upi_scam_detector']['selected_model']]['macro_f1']})"
    )
