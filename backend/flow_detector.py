"""
Flow detector: scores CIC-IDS2017-style flow records with the Sentinel models.

This is the scoring path for *measured* flows (pcap -> CICFlowMeter -> 78
features), used by the Docker network lab and by the offline evaluations.

It reuses the existing model design from model_engine.py:
  * StandardScaler over the 78 CIC-IDS2017 features
  * RandomForestClassifier(n_estimators=100, max_depth=15, class_weight="balanced")
  * IsolationForest(contamination=0.1)
  * the Adaptive Confidence Gating (ACG) blend from model_engine.predict_hybrid,
    vectorised here so it can score thousands of flows at once.

The artifacts live in backend/models/flow/ (trained by eval/train_flow_model.py
on the full CIC-IDS2017 set). The reverse-proxy keeps using backend/models/*.pkl
unchanged.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

import joblib
import numpy as np
import pandas as pd

# The 78 CIC-IDS2017 MachineLearningCVE feature columns, in the order the
# models were trained on (identical to backend/models/feature_names.pkl).
FEATURES: list[str] = [
    "Destination Port", "Flow Duration", "Total Fwd Packets", "Total Backward Packets",
    "Total Length of Fwd Packets", "Total Length of Bwd Packets",
    "Fwd Packet Length Max", "Fwd Packet Length Min", "Fwd Packet Length Mean", "Fwd Packet Length Std",
    "Bwd Packet Length Max", "Bwd Packet Length Min", "Bwd Packet Length Mean", "Bwd Packet Length Std",
    "Flow Bytes/s", "Flow Packets/s", "Flow IAT Mean", "Flow IAT Std", "Flow IAT Max", "Flow IAT Min",
    "Fwd IAT Total", "Fwd IAT Mean", "Fwd IAT Std", "Fwd IAT Max", "Fwd IAT Min",
    "Bwd IAT Total", "Bwd IAT Mean", "Bwd IAT Std", "Bwd IAT Max", "Bwd IAT Min",
    "Fwd PSH Flags", "Bwd PSH Flags", "Fwd URG Flags", "Bwd URG Flags",
    "Fwd Header Length", "Bwd Header Length", "Fwd Packets/s", "Bwd Packets/s",
    "Min Packet Length", "Max Packet Length", "Packet Length Mean", "Packet Length Std",
    "Packet Length Variance", "FIN Flag Count", "SYN Flag Count", "RST Flag Count",
    "PSH Flag Count", "ACK Flag Count", "URG Flag Count", "CWE Flag Count", "ECE Flag Count",
    "Down/Up Ratio", "Average Packet Size", "Avg Fwd Segment Size", "Avg Bwd Segment Size",
    "Fwd Header Length.1", "Fwd Avg Bytes/Bulk", "Fwd Avg Packets/Bulk", "Fwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk", "Bwd Avg Packets/Bulk", "Bwd Avg Bulk Rate",
    "Subflow Fwd Packets", "Subflow Fwd Bytes", "Subflow Bwd Packets", "Subflow Bwd Bytes",
    "Init_Win_bytes_forward", "Init_Win_bytes_backward", "act_data_pkt_fwd", "min_seg_size_forward",
    "Active Mean", "Active Std", "Active Max", "Active Min",
    "Idle Mean", "Idle Std", "Idle Max", "Idle Min",
]
assert len(FEATURES) == 78

BENIGN = "BENIGN"

# Same thresholds the reverse proxy uses (proxy_service.RISK_FLAG / RISK_BLOCK).
RISK_FLAG = 35.0
RISK_BLOCK = 60.0

DEFAULT_MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "flow")


def clean_features(df: pd.DataFrame) -> np.ndarray:
    """78-column float32 matrix with inf/NaN replaced by 0 (as model_engine does at predict time)."""
    X = df[FEATURES].to_numpy(dtype=np.float64, copy=True)
    X[~np.isfinite(X)] = 0.0
    return X.astype(np.float32)


def acg_risk(rf_conf: np.ndarray, rf_is_attack: np.ndarray, iso_raw: np.ndarray):
    """
    Vectorised Adaptive Confidence Gating, identical to model_engine.predict_hybrid:
      alpha = 1.0 if RF confidence > 0.90, 0.3 if < 0.60, else 0.6
      risk  = alpha * (RF conf if RF says attack else 0) + (1 - alpha) * iso_risk
      iso_risk = 1 - sigmoid(3 * iso_raw)
      zero-day override: RF benign, iso_raw < -0.35 and RF conf < 0.85 -> risk >= 75
    Returns (risk_0_100, zero_day_override_mask).
    """
    alpha = np.where(rf_conf > 0.90, 1.0, np.where(rf_conf < 0.60, 0.3, 0.6))
    iso_risk = 1.0 - (1.0 / (1.0 + np.exp(-3.0 * iso_raw)))
    rf_risk = np.where(rf_is_attack, rf_conf, 0.0)
    risk = np.clip(alpha * rf_risk + (1.0 - alpha) * iso_risk, 0.0, 1.0) * 100.0
    override = (~rf_is_attack) & (iso_raw < -0.35) & (rf_conf < 0.85)
    risk = np.where(override, np.maximum(risk, 75.0), risk)
    return risk, override


@dataclass
class FlowModels:
    scaler: object
    rf: object
    iso: object
    classes: np.ndarray
    manifest: dict


def load_models(model_dir: str = DEFAULT_MODEL_DIR) -> FlowModels:
    scaler = joblib.load(os.path.join(model_dir, "scaler.joblib"))
    rf = joblib.load(os.path.join(model_dir, "rf.joblib"))
    iso = joblib.load(os.path.join(model_dir, "iso.joblib"))
    classes = np.array(joblib.load(os.path.join(model_dir, "classes.joblib")))
    manifest = {}
    mpath = os.path.join(model_dir, "manifest.json")
    if os.path.exists(mpath):
        with open(mpath, encoding="utf-8") as fh:
            manifest = json.load(fh)
    return FlowModels(scaler=scaler, rf=rf, iso=iso, classes=classes, manifest=manifest)


def score_matrix(models: FlowModels, X: np.ndarray) -> pd.DataFrame:
    """Score a raw (unscaled) 78-feature matrix. One output row per flow."""
    if len(X) == 0:
        return pd.DataFrame(columns=["rf_label", "rf_conf", "iso_raw", "risk", "zero_day", "rf_alert", "hybrid_alert"])
    Xs = models.scaler.transform(X).astype(np.float32)
    proba = models.rf.predict_proba(Xs)
    idx = proba.argmax(axis=1)
    labels = models.rf.classes_[idx]
    # rf.classes_ are encoded ints when trained on encoded y; map back to names.
    if np.issubdtype(np.asarray(labels).dtype, np.integer):
        labels = models.classes[labels]
    conf = proba.max(axis=1)
    is_attack = labels != BENIGN
    iso_raw = models.iso.decision_function(Xs)
    risk, override = acg_risk(conf, is_attack, iso_raw)
    out = pd.DataFrame({
        "rf_label": np.where(override, "Potential Zero-Day", labels),
        "rf_conf": conf.round(4),
        "iso_raw": iso_raw.round(4),
        "risk": risk.round(1),
        "zero_day": override,
        "rf_alert": is_attack,
        "hybrid_alert": risk >= RISK_FLAG,
    })
    return out


def score_flows(models: FlowModels, df: pd.DataFrame) -> pd.DataFrame:
    """Score a DataFrame that has the 78 CIC-IDS2017 columns (extra columns are kept)."""
    scored = score_matrix(models, clean_features(df))
    scored.index = df.index
    return pd.concat([df, scored], axis=1)
