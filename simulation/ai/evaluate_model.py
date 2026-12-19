#!/usr/bin/env python3
"""Evaluate the serialized model on the held-out source trajectories."""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
payload = joblib.load(HERE / "titan_diagnostic_model.joblib")
test = pd.read_csv(HERE / "test.csv")
model = payload["model"]
predicted = model.predict(test[payload["features"]].to_numpy(dtype=float))
report = {
    "model": payload["model_name"],
    "rows": int(len(test)),
    "independent_test_groups": int(test["source_group"].nunique()),
    "accuracy": float(accuracy_score(test["label"], predicted)),
    "f1_weighted": float(f1_score(test["label"], predicted, average="weighted", zero_division=0)),
}
print(json.dumps(report, indent=2))
