"""Generate reproducible model evidence under ``artifacts/``.

Run from the project folder:

    python train_artifacts.py

Outputs:
    model.joblib, metrics.json, threshold_tradeoff.csv,
    feature_importance.csv, model_comparison.csv,
    confusion_matrix.png, feature_importance.png, threshold_tradeoff.png,
    churn_by_segment.png, churn_by_payment_failures.png,
    architecture.png, summary.txt
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from model_utils import (
    DEFAULT_THRESHOLD,
    TARGET,
    compare_models,
    evaluate_model,
    feature_importance,
    load_data,
    prepare_data,
    save_metrics,
    save_model_bundle,
    train_model,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = Path(os.getenv("CHURN_DATA_PATH", BASE_DIR / "data" / "customer_churn.xlsx"))
ARTIFACT_DIR = Path(os.getenv("CHURN_ARTIFACT_DIR", BASE_DIR / "artifacts"))


def plot_confusion_matrix(metrics, path):
    matrix = np.array(metrics["confusion"])
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    image = ax.imshow(matrix, cmap="Blues")
    ax.set_xticks([0, 1], ["Predicted No", "Predicted Yes"])
    ax.set_yticks([0, 1], ["Actual No", "Actual Yes"])
    for row in range(2):
        for col in range(2):
            value = matrix[row, col]
            colour = "white" if value > matrix.max() / 2 else "#1f2d3d"
            ax.text(col, row, f"{value:,}", ha="center", va="center", color=colour, fontsize=13)
    ax.set_title(f"Confusion matrix at {metrics['threshold']:.0%} threshold")
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_feature_importance(importance, path):
    top = importance.head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.barh(top["feature"], top["importance"], color="#2E86AB")
    ax.set_xlabel("Aggregated importance")
    ax.set_title("Random forest feature importance (top 12)")
    for index, value in enumerate(top["importance"]):
        ax.text(value, index, f" {value:.3f}", va="center", fontsize=8)
    ax.set_xlim(0, top["importance"].max() * 1.18)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_threshold_tradeoff(tradeoff, path, selected_threshold):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(tradeoff["threshold"], tradeoff["precision"], marker="o", label="Precision")
    ax.plot(tradeoff["threshold"], tradeoff["recall"], marker="o", label="Recall")
    ax.plot(tradeoff["threshold"], tradeoff["f1"], marker="o", label="F1")
    ax.axvline(
        selected_threshold,
        color="#C0392B",
        linestyle="--",
        label=f"Selected threshold ({selected_threshold:.0%})",
    )
    ax.set_xlabel("Decision threshold")
    ax.set_ylabel("Score")
    ax.set_title("Precision / recall trade-off by decision threshold")
    ax.set_ylim(0, 1)
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def churn_rate_table(df, column, order=None):
    """Return customers, churners and churn rate (%) for each value of a column."""
    table = (
        df.groupby(column)[TARGET]
        .agg(customers="size", churned=lambda s: (s == "Yes").sum())
        .reset_index()
    )
    table["churn_rate"] = table["churned"] / table["customers"] * 100
    if order is not None:
        table[column] = pd.Categorical(table[column], categories=order, ordered=True)
    table = table.sort_values(column).reset_index(drop=True)
    return table


def plot_churn_by_segment(df, path):
    """Bar chart of churn rate by Customer_Segment with the overall rate line."""
    table = churn_rate_table(df, "Customer_Segment", order=["Growth", "Premium", "Value"])
    overall = (df[TARGET] == "Yes").mean() * 100
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    bars = ax.bar(
        table["Customer_Segment"].astype(str),
        table["churn_rate"],
        color=["#2E86AB", "#5DA9C4", "#9CC7D9"],
        width=0.58,
    )
    ax.axhline(
        overall,
        color="#C0392B",
        linestyle="--",
        linewidth=1.2,
        label=f"Overall churn {overall:.2f}%",
    )
    for bar, row in zip(bars, table.itertuples(index=False)):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            row.churn_rate + 0.5,
            f"{row.churn_rate:.2f}%\n({row.churned}/{row.customers})",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )
    ax.set_ylim(0, max(table["churn_rate"].max(), overall) * 1.30)
    ax.set_ylabel("Churn rate (%)")
    ax.set_title("Churn rate by customer segment")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_churn_by_payment_failures(df, path):
    """Bar chart of churn rate by Payment_Failures_90D with the overall rate line."""
    table = churn_rate_table(df, "Payment_Failures_90D")
    overall = (df[TARGET] == "Yes").mean() * 100
    fig, ax = plt.subplots(figsize=(6.6, 3.9))
    bars = ax.bar(
        table["Payment_Failures_90D"].astype(str),
        table["churn_rate"],
        color="#2E86AB",
        width=0.62,
    )
    ax.axhline(
        overall,
        color="#C0392B",
        linestyle="--",
        linewidth=1.2,
        label=f"Overall churn {overall:.2f}%",
    )
    for bar, row in zip(bars, table.itertuples(index=False)):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            row.churn_rate + 0.5,
            f"{row.churn_rate:.2f}%\n({row.churned}/{row.customers})",
            ha="center",
            va="bottom",
            fontsize=8,
        )
    ax.set_ylim(0, max(table["churn_rate"].max(), overall) * 1.30)
    ax.set_xlabel("Payment failures in last 90 days")
    ax.set_ylabel("Churn rate (%)")
    ax.set_title("Churn rate by payment failures (90D)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_architecture(path):
    """Draw a simple component and data-flow diagram for the workbook."""
    fig, ax = plt.subplots(figsize=(11, 7.2))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    def box(x, y, width, height, text, facecolor):
        patch = FancyBboxPatch(
            (x, y),
            width,
            height,
            boxstyle="round,pad=0.08,rounding_size=0.14",
            linewidth=1.2,
            edgecolor="#1F3A5F",
            facecolor=facecolor,
        )
        ax.add_patch(patch)
        ax.text(
            x + width / 2,
            y + height / 2,
            text,
            ha="center",
            va="center",
            fontsize=9,
            color="#12263A",
        )

    def arrow(start, end, label=""):
        ax.add_patch(
            FancyArrowPatch(
                start,
                end,
                arrowstyle="-|>",
                mutation_scale=14,
                linewidth=1.4,
                color="#1F3A5F",
            )
        )
        if label:
            ax.text(
                (start[0] + end[0]) / 2 + 0.08,
                (start[1] + end[1]) / 2,
                label,
                fontsize=7.5,
                color="#555555",
            )

    # Analytics pipeline (model_utils.py)
    box(4.2, 6.2, 3.6, 0.65, "Client dataset\nExcel, 2,200 x 15", "#DCEBF7")
    box(4.2, 5.3, 3.6, 0.65, "Data preparation\nclean target, blanks -> NA", "#DCEBF7")
    box(4.2, 4.4, 3.6, 0.65, "Feature pipeline\nimpute, scale, one-hot", "#DCEBF7")
    box(4.2, 3.5, 3.6, 0.65, "Random forest\n300 trees, balanced", "#DCEBF7")
    box(4.2, 2.6, 3.6, 0.65, "Evaluation\nthreshold + metrics", "#DCEBF7")
    box(4.2, 1.7, 3.6, 0.65, "Evidence artifacts\nmodel.joblib, metrics.json", "#DCEBF7")

    # Application layer (app.py)
    box(8.7, 4.4, 2.9, 0.65, "Streamlit UI\n6 pages", "#D8F3DC")
    box(8.7, 3.5, 2.9, 0.65, "Prediction output\nrisk + suggested action", "#D8F3DC")
    box(8.7, 2.6, 2.9, 0.65, "Docker container\nport 8501", "#D8F3DC")

    # User
    box(8.7, 5.4, 2.9, 0.65, "Retention user\nanalyst / manager", "#FFF3CD")

    # Vertical analytics flow
    arrow((6.0, 6.2), (6.0, 5.95))
    arrow((6.0, 5.3), (6.0, 5.05))
    arrow((6.0, 4.4), (6.0, 4.15))
    arrow((6.0, 3.5), (6.0, 3.25))
    arrow((6.0, 2.6), (6.0, 2.35))

    # Model -> UI and UI -> output -> Docker
    arrow((7.8, 3.83), (8.7, 4.73), "loads pipeline")
    arrow((10.15, 5.4), (10.15, 5.05))
    arrow((10.15, 4.4), (10.15, 4.15))
    arrow((10.15, 3.5), (10.15, 3.25))

    # Group labels
    ax.text(6.0, 7.0, "Analytics and model layer  (model_utils.py)",
            ha="center", fontsize=10, fontweight="bold", color="#1F3A5F")
    ax.text(10.15, 6.5, "Application layer  (app.py)",
            ha="center", fontsize=10, fontweight="bold", color="#1F5F3A")

    ax.set_title(
        "AI-Powered Customer Intelligence and Retention Platform - architecture and data flow",
        fontsize=11,
        color="#12263A",
    )
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    if not DATA_PATH.exists():
        raise SystemExit(f"Dataset not found: {DATA_PATH}")

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    raw = load_data(DATA_PATH)
    df = prepare_data(raw)

    bundle = train_model(df)
    metrics = evaluate_model(
        bundle["model"], bundle["X_test"], bundle["y_test"], DEFAULT_THRESHOLD
    )
    importance = feature_importance(bundle["model"], bundle["feature_columns"])
    comparison = compare_models(df)

    save_model_bundle(
        ARTIFACT_DIR / "model.joblib",
        bundle["model"],
        bundle["feature_columns"],
        metrics=metrics,
        threshold=DEFAULT_THRESHOLD,
    )
    save_metrics(ARTIFACT_DIR / "metrics.json", metrics)

    tradeoff = pd.DataFrame(metrics["threshold_table"])
    tradeoff.to_csv(ARTIFACT_DIR / "threshold_tradeoff.csv", index=False)
    importance.to_csv(ARTIFACT_DIR / "feature_importance.csv", index=False)
    comparison.to_csv(ARTIFACT_DIR / "model_comparison.csv", index=False)

    plot_confusion_matrix(metrics, ARTIFACT_DIR / "confusion_matrix.png")
    plot_feature_importance(importance, ARTIFACT_DIR / "feature_importance.png")
    plot_threshold_tradeoff(
        tradeoff, ARTIFACT_DIR / "threshold_tradeoff.png", DEFAULT_THRESHOLD
    )
    plot_churn_by_segment(df, ARTIFACT_DIR / "churn_by_segment.png")
    plot_churn_by_payment_failures(df, ARTIFACT_DIR / "churn_by_payment_failures.png")
    plot_architecture(ARTIFACT_DIR / "architecture.png")

    summary_lines = [
        "AI-Powered Customer Intelligence and Retention Platform",
        "Model evidence summary",
        "=" * 55,
        f"Dataset rows: {len(df):,}",
        f"Churned: {(df[TARGET] == 'Yes').sum():,} ({(df[TARGET] == 'Yes').mean():.2%})",
        f"Features used: {len(bundle['feature_columns'])}",
        f"Decision threshold: {DEFAULT_THRESHOLD:.0%}",
        f"Test rows: {metrics['test_rows']:,}",
        f"Actual churners in test set: {metrics['actual_churners']:,}",
        f"Accuracy: {metrics['accuracy']:.4f}",
        f"Precision: {metrics['precision']:.4f}",
        f"Recall: {metrics['recall']:.4f}",
        f"F1-score: {metrics['f1']:.4f}",
        f"ROC-AUC: {metrics['roc_auc']:.4f}",
        f"Majority-class baseline accuracy: {metrics['baseline_accuracy']:.4f}",
        f"Confusion matrix [[TN, FP], [FN, TP]]: {metrics['confusion']}",
    ]
    (ARTIFACT_DIR / "summary.txt").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

    print("\n".join(summary_lines))
    print("\nModel comparison:")
    print(comparison.to_string(index=False))
    print(f"\nArtifacts written to: {ARTIFACT_DIR}")


if __name__ == "__main__":
    main()
