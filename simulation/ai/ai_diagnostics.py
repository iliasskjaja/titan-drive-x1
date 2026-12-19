#!/usr/bin/env python3
"""Fault-diagnosis dataset generated from the simulated scenarios, with group-safe training and evaluation.

The AI output never replaces the deterministic fault manager. All data are
virtual; no industrial or automotive performance is claimed.
"""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import sys
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "simulation"))
from titan_sim.parameters import NOMINAL_CONFIG, NOMINAL_MOTOR  # noqa: E402
from titan_sim.plant import varied_motor  # noqa: E402
from titan_sim.run_simulations import run_one_scenario  # noqa: E402
from titan_sim.scenarios import SCENARIO_MAP, get_scenario  # noqa: E402

OUT = ROOT / "simulation/ai"
NORMAL_SOURCES = ["SIM01", "SIM02", "SIM03", "SIM04", "SIM05", "SIM06",
                  "SIM10", "SIM11", "SIM12", "SIM13", "SIM23", "SIM24", "SIM25"]
FAULT_LABELS = {
    "SIM14": "OVERLOAD", "SIM15": "CURRENT_SENSOR_FAULT",
    "SIM17": "OVERTEMPERATURE", "SIM18": "UNDERVOLTAGE",
    "SIM19": "OVERVOLTAGE", "SIM20": "ROTOR_BLOCKED",
    "SIM07": "PARAMETER_DEGRADATION", "SIM08": "PARAMETER_DEGRADATION",
    "SIM09": "PARAMETER_DEGRADATION",
}
AUGMENTED = {
    "SIM14_B": ("SIM14", {"load": 0.22}),
    "SIM14_C": ("SIM14", {"load": 0.28}),
    "SIM15_B": ("SIM15", {}),
    "SIM17_B": ("SIM17", {}),
    "SIM18_B": ("SIM18", {}),
    "SIM19_B": ("SIM19", {}),
    "SIM20_B": ("SIM20", {}),
    "SIM07_B": ("SIM07", {}),
}
FEATURES = [
    "current_mean_A", "current_std_A", "current_rms_A", "current_min_A", "current_max_A",
    "speed_mean_rpm", "speed_std_rpm", "speed_min_rpm", "speed_max_rpm",
    "vbus_mean_V", "voltage_mean_V", "voltage_std_V", "temperature_mean_C",
    "temperature_max_C", "load_mean_Nm", "power_mean_W", "current_slope_A_s",
    "speed_slope_rpm_s", "speed_error_mean_rpm", "current_ref_mean_A", "duty_mean",
]


def _augmented_frames() -> dict[str, pd.DataFrame]:
    frames: dict[str, pd.DataFrame] = {}
    for index, (source, (base_sid, changes)) in enumerate(AUGMENTED.items()):
        base = get_scenario(base_sid)
        scenario = replace(base, duration=1.6, noise_current=0.01, noise_speed=0.5, **changes)
        motor = varied_motor(NOMINAL_MOTOR, resistance_scale=1.0 + 0.01 * (index % 3),
                             inertia_scale=1.0 - 0.01 * (index % 2))
        data, _ = run_one_scenario(scenario, motor=motor, seed_offset=3000 + index,
                                   save=False, make_plots=False)
        frames[source] = pd.DataFrame(data)
        print(f"AI trajectory: {source} from {base_sid}", flush=True)
    return frames


def _feature_row(segment: pd.DataFrame) -> dict[str, float]:
    current = segment["current_A"].to_numpy(dtype=float)
    speed = segment["speed_rpm"].to_numpy(dtype=float)
    voltage = segment["voltage_V"].to_numpy(dtype=float)
    vbus = segment["vbus_V"].to_numpy(dtype=float)
    temp = segment["temperature_C"].to_numpy(dtype=float)
    load = segment["load_Nm"].to_numpy(dtype=float)
    power = segment["power_elec_W"].to_numpy(dtype=float)
    current_ref = segment["current_ref_A"].to_numpy(dtype=float)
    ref_speed = segment["speed_ref_rpm"].to_numpy(dtype=float)
    duration = max(float(segment["time_s"].iloc[-1] - segment["time_s"].iloc[0]), 1e-9)
    duty = np.divide(voltage, vbus, out=np.zeros_like(voltage), where=np.abs(vbus) > 1e-9)
    return {
        "current_mean_A": float(np.mean(current)), "current_std_A": float(np.std(current)),
        "current_rms_A": float(np.sqrt(np.mean(current ** 2))),
        "current_min_A": float(np.min(current)), "current_max_A": float(np.max(current)),
        "speed_mean_rpm": float(np.mean(speed)), "speed_std_rpm": float(np.std(speed)),
        "speed_min_rpm": float(np.min(speed)), "speed_max_rpm": float(np.max(speed)),
        "vbus_mean_V": float(np.mean(vbus)), "voltage_mean_V": float(np.mean(voltage)),
        "voltage_std_V": float(np.std(voltage)), "temperature_mean_C": float(np.mean(temp)),
        "temperature_max_C": float(np.max(temp)), "load_mean_Nm": float(np.mean(load)),
        "power_mean_W": float(np.mean(power)),
        "current_slope_A_s": float((current[-1] - current[0]) / duration),
        "speed_slope_rpm_s": float((speed[-1] - speed[0]) / duration),
        "speed_error_mean_rpm": float(np.mean(speed - ref_speed)),
        "current_ref_mean_A": float(np.nanmean(current_ref)),
        "duty_mean": float(np.mean(duty)),
    }


def _windows(frame: pd.DataFrame, source: str, base_sid: str) -> list[dict[str, Any]]:
    if base_sid in NORMAL_SOURCES:
        start_allowed, label = 0.0, "NORMAL"
    elif base_sid == "SIM14":
        start_allowed, label = 0.20, "OVERLOAD"
    elif base_sid in FAULT_LABELS:
        start_allowed, label = 0.80, FAULT_LABELS[base_sid]
    else:
        return []
    rows: list[dict[str, Any]] = []
    window = 0.10
    hop = 0.05
    duration = float(frame["time_s"].iloc[-1])
    start = start_allowed
    while start + window <= duration + 1e-9:
        segment = frame[(frame["time_s"] >= start - 1e-9) &
                        (frame["time_s"] <= start + window + 1e-9)]
        if len(segment) >= 10:
            row = _feature_row(segment)
            row.update({"label": label, "source_group": source, "base_scenario": base_sid,
                        "window_start_s": start, "window_end_s": start + window})
            rows.append(row)
        start += hop
    return rows


def prepare_dataset() -> pd.DataFrame:
    OUT.mkdir(parents=True, exist_ok=True)
    augmented = _augmented_frames()
    rows: list[dict[str, Any]] = []
    for source in NORMAL_SOURCES + list(FAULT_LABELS):
        frame = pd.read_csv(ROOT / "simulation/results" / "csv" / f"{source}.csv")
        rows.extend(_windows(frame, source, source))
    for source, frame in augmented.items():
        base_sid = AUGMENTED[source][0]
        rows.extend(_windows(frame, source, base_sid))
    dataset = pd.DataFrame(rows)
    if dataset.empty:
        raise RuntimeError("No AI windows generated")
    # Group-safe split: complete source trajectories are assigned to train or
    # test. The final source of every class is held out; two normal sources are
    # held out to make the normal class test less dominant.
    test_groups: set[str] = set()
    for label in sorted(dataset["label"].unique()):
        groups = sorted(dataset.loc[dataset["label"] == label, "source_group"].unique())
        if len(groups) < 2:
            raise RuntimeError(f"Insufficient independent groups for {label}: {groups}")
        test_groups.add(groups[-1])
        if label == "NORMAL" and len(groups) >= 3:
            test_groups.add(groups[-2])
    dataset["split"] = np.where(dataset["source_group"].isin(test_groups), "TEST", "TRAIN")
    dataset.to_csv(OUT / "dataset.csv", index=False)
    dataset[dataset["split"] == "TRAIN"].to_csv(OUT / "train.csv", index=False)
    dataset[dataset["split"] == "TEST"].to_csv(OUT / "test.csv", index=False)
    print(f"Dataset: {len(dataset)} windows, {dataset['source_group'].nunique()} independent trajectories")
    print(dataset.groupby(["split", "label"]).size())
    return dataset


def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_weighted": float(precision_score(y_true, y_pred, average="weighted", zero_division=0)),
        "recall_weighted": float(recall_score(y_true, y_pred, average="weighted", zero_division=0)),
        "f1_weighted": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
    }


def train_models() -> dict[str, Any]:
    train = pd.read_csv(OUT / "train.csv")
    test = pd.read_csv(OUT / "test.csv")
    X_train = train[FEATURES].to_numpy(dtype=float)
    X_test = test[FEATURES].to_numpy(dtype=float)
    y_train = train["label"].to_numpy()
    y_test = test["label"].to_numpy()
    models = {
        "RandomForest": Pipeline([("scale", StandardScaler()),
                                  ("model", RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=1))]),
        "SVM": Pipeline([("scale", StandardScaler()),
                         ("model", SVC(kernel="rbf", probability=True, random_state=42))]),
        "LogisticRegression": Pipeline([("scale", StandardScaler()),
                                        ("model", LogisticRegression(max_iter=3000, random_state=42))]),
    }
    evaluation_rows: list[dict[str, Any]] = []
    fitted: dict[str, Pipeline] = {}
    predictions: dict[str, np.ndarray] = {}
    for name, pipeline in models.items():
        print("Training:", name, flush=True)
        pipeline.fit(X_train, y_train)
        pred = pipeline.predict(X_test)
        fitted[name] = pipeline
        predictions[name] = pred
        evaluation_rows.append({"model": name, **_metrics(y_test, pred)})
    evaluation = pd.DataFrame(evaluation_rows).sort_values("f1_weighted", ascending=False)
    evaluation.to_csv(OUT / "model_evaluation.csv", index=False)
    best_name = evaluation.iloc[0]["model"]
    best = fitted[best_name]
    best_pred = predictions[best_name]
    labels = sorted(dataset_labels := sorted(set(y_train) | set(y_test)))
    cm = confusion_matrix(y_test, best_pred, labels=labels)
    prediction_frame = test[["source_group", "window_start_s", "label"]].copy()
    prediction_frame["predicted"] = best_pred
    prediction_frame["model"] = best_name
    prediction_frame.to_csv(OUT / "test_predictions.csv", index=False)
    # RandomForest feature importance is computed from the same training data.
    rf = fitted["RandomForest"].named_steps["model"]
    importance = pd.DataFrame({"feature": FEATURES, "importance": rf.feature_importances_})
    importance = importance.sort_values("importance", ascending=False)
    importance.to_csv(OUT / "feature_importance.csv", index=False)
    # Multiclass one-vs-rest ROC for the selected probabilistic classifier.
    probabilities = best.predict_proba(X_test)
    classes = list(best.classes_)
    fig_roc, ax_roc = plt.subplots(figsize=(7, 6))
    roc_rows = []
    for index, label in enumerate(classes):
        binary = (y_test == label).astype(int)
        if len(np.unique(binary)) < 2:
            continue
        fpr, tpr, _ = roc_curve(binary, probabilities[:, index])
        auc = roc_auc_score(binary, probabilities[:, index])
        roc_rows.append({"class": label, "one_vs_rest_auc": float(auc)})
        ax_roc.plot(fpr, tpr, label=f"{label} (AUC={auc:.3f})", lw=1.2)
    ax_roc.plot([0, 1], [0, 1], "k--", lw=0.8)
    ax_roc.set(xlabel="False positive rate", ylabel="True positive rate",
               title=f"One-vs-rest ROC — {best_name} (held-out test groups)")
    ax_roc.legend(fontsize=7, loc="lower right")
    fig_roc.tight_layout()
    fig_roc.savefig(OUT / "roc_curves.png", dpi=180, bbox_inches="tight")
    fig_roc.savefig(OUT / "roc_curves.svg", bbox_inches="tight")
    plt.close(fig_roc)
    pd.DataFrame(roc_rows).to_csv(OUT / "roc_auc.csv", index=False)
    # Confusion matrix figure.
    fig_cm, ax_cm = plt.subplots(figsize=(8, 7))
    image = ax_cm.imshow(cm, cmap="Blues")
    ax_cm.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax_cm.set_yticks(range(len(labels)), labels)
    ax_cm.set(xlabel="Predicted", ylabel="Actual", title=f"Confusion matrix — {best_name}")
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax_cm.text(j, i, str(cm[i, j]), ha="center", va="center",
                       color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=8)
    fig_cm.colorbar(image, ax=ax_cm)
    fig_cm.tight_layout()
    fig_cm.savefig(OUT / "confusion_matrix.png", dpi=180, bbox_inches="tight")
    fig_cm.savefig(OUT / "confusion_matrix.svg", bbox_inches="tight")
    plt.close(fig_cm)
    # Isolation Forest fitted only on normal training trajectories.
    normal_train = X_train[y_train == "NORMAL"]
    iso = IsolationForest(n_estimators=200, contamination=0.05, random_state=42)
    iso.fit(normal_train)
    anomaly_score = -iso.score_samples(X_test)  # larger means more anomalous
    anomaly_auc = roc_auc_score((y_test != "NORMAL").astype(int), anomaly_score)
    pd.DataFrame({"source_group": test["source_group"], "actual": y_test,
                  "anomaly_score": anomaly_score}).to_csv(OUT / "anomaly_scores.csv", index=False)
    fpr, tpr, _ = roc_curve((y_test != "NORMAL").astype(int), anomaly_score)
    fig_anom, ax_anom = plt.subplots(figsize=(6, 5))
    ax_anom.plot(fpr, tpr, color="#00A8CC", label=f"Isolation Forest AUC={anomaly_auc:.3f}")
    ax_anom.plot([0, 1], [0, 1], "k--", lw=0.8)
    ax_anom.set(xlabel="False positive rate", ylabel="True positive rate",
                title="Anomaly detection — normal vs fault windows")
    ax_anom.legend()
    fig_anom.tight_layout()
    fig_anom.savefig(OUT / "anomaly_roc.png", dpi=180, bbox_inches="tight")
    fig_anom.savefig(OUT / "anomaly_roc.svg", bbox_inches="tight")
    plt.close(fig_anom)
    model_payload = {
        "model": best, "model_name": best_name, "features": FEATURES,
        "classes": classes, "training_groups": sorted(train["source_group"].unique()),
        "test_groups": sorted(test["source_group"].unique()),
        "deterministic_protection_required": True,
    }
    joblib.dump(model_payload, OUT / "titan_diagnostic_model.joblib")
    summary = {
        "split_method": "complete source trajectories held out; scalers fitted on training data only",
        "dataset_rows": int(len(train) + len(test)),
        "train_rows": int(len(train)), "test_rows": int(len(test)),
        "train_groups": int(train["source_group"].nunique()),
        "test_groups": int(test["source_group"].nunique()),
        "models": evaluation.to_dict(orient="records"),
        "selected_model": best_name,
        "isolation_forest_anomaly_auc": float(anomaly_auc),
        "classes": labels,
        "warning": "Deterministic protections remain authoritative; the classifier is a supplementary diagnostic layer.",
    }
    (OUT / "ai_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    prepare_dataset()
    train_models()


if __name__ == "__main__":
    main()
