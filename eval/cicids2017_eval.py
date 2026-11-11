"""
Honest re-evaluation of the Sentinel flow models on CIC-IDS2017.

Why this exists
---------------
model_engine.train_all_models() reports ~100% because it (a) reads only the
first 25,000 rows of each CSV (so most attack classes never appear), and
(b) applies SMOTE *before* the train/test split, so synthetic test rows are
interpolated from training rows. Those numbers are in-sample.

This script uses the full MachineLearningCVE CSVs and the same model design
(StandardScaler + RF(100 trees, depth 15, balanced) + IsolationForest(0.1) +
ACG hybrid), and reports two splits:

  random   stratified 70/30 split of all rows (the usual benchmark split).
           Also measures how many test rows have an exact duplicate in train.
  day      leave-one-day-out: train on four capture days, test on the fifth.
           Every attack in the held-out day is a type the model never saw,
           so this measures detection of unseen attacks plus false positives
           on a day of benign traffic it never saw.

Usage
-----
  python eval/cicids2017_eval.py --data D:/MachineLearningCSV/MachineLearningCVE
  python eval/cicids2017_eval.py --only random        # one split
Results are written to eval/results/*.json and summarised by eval/report.py.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
from flow_detector import BENIGN, FEATURES, RISK_FLAG, acg_risk  # noqa: E402

DAY_FILES = {
    "Monday": ["Monday-WorkingHours.pcap_ISCX.csv"],
    "Tuesday": ["Tuesday-WorkingHours.pcap_ISCX.csv"],
    "Wednesday": ["Wednesday-workingHours.pcap_ISCX.csv"],
    "Thursday": [
        "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv",
        "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv",
    ],
    "Friday": [
        "Friday-WorkingHours-Morning.pcap_ISCX.csv",
        "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv",
        "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv",
    ],
}

RESULTS_DIR = os.path.join(ROOT, "eval", "results")
CACHE_DIR = os.path.join(ROOT, "eval", ".cache")


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ── data ──────────────────────────────────────────────────────────────────────

def normalise_label(s: pd.Series) -> pd.Series:
    # The CSVs use a cp1252 en dash in "Web Attack – Brute Force"; make it ASCII.
    return s.astype(str).str.replace(r"[^\x00-\x7F]+", "-", regex=True).str.strip()


def load_cicids2017(data_dir: str) -> tuple[pd.DataFrame, dict]:
    cache = os.path.join(CACHE_DIR, "cicids2017_clean.parquet")
    info_path = os.path.join(CACHE_DIR, "cicids2017_clean.json")
    if os.path.exists(cache) and os.path.exists(info_path):
        log(f"loading cached {cache}")
        with open(info_path, encoding="utf-8") as fh:
            return pd.read_parquet(cache), json.load(fh)

    frames = []
    raw_rows = 0
    dropped = 0
    for day, files in DAY_FILES.items():
        for fname in files:
            path = os.path.join(data_dir, fname)
            log(f"reading {fname}")
            df = pd.read_csv(path, encoding="latin-1", low_memory=False)
            df.columns = df.columns.str.strip()
            missing = [c for c in FEATURES + ["Label"] if c not in df.columns]
            if missing:
                raise SystemExit(f"{fname}: missing columns {missing}")
            raw_rows += len(df)
            vals = df[FEATURES].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float64)
            ok = np.isfinite(vals).all(axis=1)
            dropped += int((~ok).sum())
            out = pd.DataFrame(vals[ok].astype(np.float32), columns=FEATURES)
            out["Label"] = normalise_label(df["Label"]).to_numpy()[ok]
            out["Day"] = day
            out["File"] = fname
            frames.append(out)
            del df, vals

    full = pd.concat(frames, ignore_index=True)
    del frames
    for col in ("Label", "Day", "File"):
        full[col] = full[col].astype("category")

    info = {
        "raw_rows": int(raw_rows),
        "rows_dropped_nan_or_inf": dropped,
        "rows": int(len(full)),
        "label_counts": {k: int(v) for k, v in full["Label"].astype(str).value_counts().items()},
        "day_label_counts": {
            day: {k: int(v) for k, v in g["Label"].astype(str).value_counts().items()}
            for day, g in full.groupby(full["Day"].astype(str))
        },
    }
    os.makedirs(CACHE_DIR, exist_ok=True)
    full.to_parquet(cache, index=False)
    with open(info_path, "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=2)
    log(f"cleaned rows: {len(full):,} (dropped {dropped:,} with NaN/inf)")
    return full, info


# ── model (same design as model_engine.train_all_models) ──────────────────────

def fit_models(X: np.ndarray, y: np.ndarray, seed: int = 42):
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X).astype(np.float32, copy=False)
    rf = RandomForestClassifier(
        n_estimators=100, max_depth=15, random_state=seed, n_jobs=-1, class_weight="balanced"
    )
    t0 = time.time()
    rf.fit(Xs, y)
    log(f"  RF fit on {len(Xs):,} rows in {time.time() - t0:.0f}s")
    iso = IsolationForest(contamination=0.1, random_state=seed, n_jobs=-1)
    iso.fit(Xs)
    return scaler, rf, iso


def predict(scaler, rf, iso, X: np.ndarray) -> dict:
    Xs = scaler.transform(X).astype(np.float32, copy=False)
    proba = rf.predict_proba(Xs)
    labels = rf.classes_[proba.argmax(axis=1)]
    conf = proba.max(axis=1)
    iso_raw = iso.decision_function(Xs)
    risk, override = acg_risk(conf, labels != BENIGN, iso_raw)
    return {"rf_label": labels, "rf_conf": conf, "risk": risk, "zero_day": override}


# ── metrics ───────────────────────────────────────────────────────────────────

def binary_metrics(y_true: np.ndarray, alert: np.ndarray) -> dict:
    """Detection rate per true label (share flagged as attack) + overall FPR."""
    is_attack = y_true != BENIGN
    benign_n = int((~is_attack).sum())
    attack_n = int(is_attack.sum())
    fp = int((alert & ~is_attack).sum())
    tp = int((alert & is_attack).sum())
    per_label = {}
    for lab in sorted(set(y_true)):
        m = y_true == lab
        per_label[lab] = {"flows": int(m.sum()), "flagged": int(alert[m].sum()),
                          "rate": round(float(alert[m].mean()), 4)}
    return {
        "attack_flows": attack_n,
        "benign_flows": benign_n,
        "detection_rate": round(tp / attack_n, 4) if attack_n else None,
        "false_positive_rate": round(fp / benign_n, 4) if benign_n else None,
        "false_positives": fp,
        "per_label": per_label,
    }


def multiclass_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    labels = sorted(set(y_true))
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, labels=labels, average="weighted", zero_division=0)), 4),
        "per_class": {
            lab: {"support": int(s[i]), "precision": round(float(p[i]), 4),
                  "recall": round(float(r[i]), 4), "f1": round(float(f[i]), 4)}
            for i, lab in enumerate(labels)
        },
    }


def row_hashes(X: np.ndarray) -> np.ndarray:
    return pd.util.hash_pandas_object(pd.DataFrame(X), index=False).to_numpy()


def evaluate(y_true: np.ndarray, pred: dict) -> dict:
    return {
        "multiclass": multiclass_metrics(y_true, pred["rf_label"]),
        "rf_binary": binary_metrics(y_true, pred["rf_label"] != BENIGN),
        "hybrid_binary": binary_metrics(y_true, pred["risk"] >= RISK_FLAG),
        "zero_day_overrides": int(pred["zero_day"].sum()),
    }


# ── experiments ───────────────────────────────────────────────────────────────

def run_random(df: pd.DataFrame) -> dict:
    log("random split: stratified 70/30, seed 42")
    X = df[FEATURES].to_numpy()
    y = df["Label"].astype(str).to_numpy()
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=42, stratify=y)
    del X
    dup = np.isin(row_hashes(X_te), row_hashes(X_tr))
    scaler, rf, iso = fit_models(X_tr, y_tr)
    pred = predict(scaler, rf, iso, X_te)
    res = evaluate(y_te, pred)
    res.update({
        "split": "random stratified 70/30 (seed 42)",
        "train_rows": int(len(X_tr)),
        "test_rows": int(len(X_te)),
        "test_rows_with_exact_duplicate_in_train": int(dup.sum()),
        "test_duplicate_share": round(float(dup.mean()), 4),
    })
    # Same metrics restricted to test rows that do NOT appear in train.
    uniq = ~dup
    sub = {k: v[uniq] for k, v in pred.items()}
    res["test_rows_not_in_train"] = evaluate(y_te[uniq], sub)
    return res


def run_day_holdout(df: pd.DataFrame) -> dict:
    out = {"split": "leave-one-day-out (train on 4 days, test on the 5th)", "days": {}}
    for day in DAY_FILES:
        log(f"day hold-out: testing on {day}")
        test_m = (df["Day"].astype(str) == day).to_numpy()
        X_tr = df.loc[~test_m, FEATURES].to_numpy()
        y_tr = df.loc[~test_m, "Label"].astype(str).to_numpy()
        X_te = df.loc[test_m, FEATURES].to_numpy()
        y_te = df.loc[test_m, "Label"].astype(str).to_numpy()
        scaler, rf, iso = fit_models(X_tr, y_tr)
        pred = predict(scaler, rf, iso, X_te)
        seen = set(y_tr)
        res = {
            "train_rows": int(len(X_tr)),
            "test_rows": int(len(X_te)),
            "test_labels_seen_in_training": sorted(set(y_te) & seen),
            "test_labels_unseen_in_training": sorted(set(y_te) - seen),
            "rf_binary": binary_metrics(y_te, pred["rf_label"] != BENIGN),
            "hybrid_binary": binary_metrics(y_te, pred["risk"] >= RISK_FLAG),
            "zero_day_overrides": int(pred["zero_day"].sum()),
            "rf_predicted_label_counts": {k: int(v) for k, v in pd.Series(pred["rf_label"]).value_counts().items()},
        }
        out["days"][day] = res
        log(f"  {day}: RF detection {res['rf_binary']['detection_rate']}  FPR {res['rf_binary']['false_positive_rate']}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.environ.get("CICIDS2017_DIR", r"D:\MachineLearningCSV\MachineLearningCVE"))
    ap.add_argument("--only", choices=["random", "day"], default=None)
    args = ap.parse_args()

    os.makedirs(RESULTS_DIR, exist_ok=True)
    df, info = load_cicids2017(args.data)
    with open(os.path.join(RESULTS_DIR, "dataset.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=2)

    if args.only in (None, "random"):
        res = run_random(df)
        with open(os.path.join(RESULTS_DIR, "cicids2017_random_split.json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=2)
        log(f"random split: acc {res['multiclass']['accuracy']}  macroF1 {res['multiclass']['macro_f1']}  "
            f"FPR {res['rf_binary']['false_positive_rate']}  dup share {res['test_duplicate_share']}")

    if args.only in (None, "day"):
        res = run_day_holdout(df)
        with open(os.path.join(RESULTS_DIR, "cicids2017_day_holdout.json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=2)
    log("done")


if __name__ == "__main__":
    main()
