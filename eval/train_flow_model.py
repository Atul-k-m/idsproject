"""
Train the deployable flow models used by the lab sensor path.

Same design as model_engine.train_all_models (StandardScaler + RF(100 trees,
depth 15, class_weight="balanced") + IsolationForest(contamination=0.1)),
but fit on every cleaned row of CIC-IDS2017 instead of the first 25,000 rows
per file, and without SMOTE. The lab traffic is never used for training.

  python eval/train_flow_model.py [--data D:/MachineLearningCSV/MachineLearningCVE]

Writes backend/models/flow/{scaler,rf,iso,classes}.joblib + manifest.json.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys

import joblib
import sklearn

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cicids2017_eval import FEATURES, ROOT, fit_models, load_cicids2017, log  # noqa: E402

OUT_DIR = os.path.join(ROOT, "backend", "models", "flow")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.environ.get("CICIDS2017_DIR", r"D:\MachineLearningCSV\MachineLearningCVE"))
    args = ap.parse_args()

    df, info = load_cicids2017(args.data)
    X = df[FEATURES].to_numpy()
    y = df["Label"].astype(str).to_numpy()
    del df
    log(f"training on all {len(X):,} rows")
    scaler, rf, iso = fit_models(X, y)

    os.makedirs(OUT_DIR, exist_ok=True)
    joblib.dump(scaler, os.path.join(OUT_DIR, "scaler.joblib"))
    joblib.dump(rf, os.path.join(OUT_DIR, "rf.joblib"), compress=3)
    joblib.dump(iso, os.path.join(OUT_DIR, "iso.joblib"), compress=3)
    joblib.dump(list(rf.classes_), os.path.join(OUT_DIR, "classes.joblib"))
    manifest = {
        "trained_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "training_data": "CIC-IDS2017 MachineLearningCVE, all 8 CSVs, rows with NaN/inf dropped",
        "training_rows": int(len(X)),
        "label_counts": info["label_counts"],
        "classes": [str(c) for c in rf.classes_],
        "features": FEATURES,
        "model": "StandardScaler + RandomForest(n_estimators=100, max_depth=15, class_weight=balanced) "
                 "+ IsolationForest(contamination=0.1) + ACG blend",
        "sklearn": sklearn.__version__,
    }
    with open(os.path.join(OUT_DIR, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    sizes = {f: os.path.getsize(os.path.join(OUT_DIR, f)) // 1024 for f in os.listdir(OUT_DIR)}
    log(f"saved to {OUT_DIR}: {sizes} KiB")


if __name__ == "__main__":
    main()
