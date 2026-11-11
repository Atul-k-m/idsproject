"""
Map CICFlowMeter CSV output onto the 78 CIC-IDS2017 MachineLearningCVE columns.

The CIC-IDS2017 CSVs were written by CICFlowMeter-V3. The lab sensor runs
CICFlowMeter-V4 (github.com/ahlashkari/CICFlowMeter), which computes the same
features but renames some columns, e.g.

    V4 output                      CIC-IDS2017 column
    Dst Port                    -> Destination Port
    Total Fwd Packet            -> Total Fwd Packets
    Total Bwd packets           -> Total Backward Packets
    Packet Length Min           -> Min Packet Length
    CWR Flag Count              -> CWE Flag Count
    Fwd Segment Size Avg        -> Avg Fwd Segment Size
    FWD Init Win Bytes          -> Init_Win_bytes_forward
    Fwd Act Data Pkts           -> act_data_pkt_fwd
    Fwd Seg Size Min            -> min_seg_size_forward
    (Fwd Header Length, again)  -> Fwd Header Length.1   (V3 wrote it twice)

Short CSE-CIC-IDS2018-style names (Tot Fwd Pkts, Flow Byts/s, ...) and the V3
names themselves are accepted too. Any of the 78 features that cannot be
found raises, rather than being silently zero-filled.
"""

from __future__ import annotations

import datetime as dt
import io
import re

import numpy as np
import pandas as pd

from flow_detector import FEATURES


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


# CIC-IDS2017 name -> other spellings seen in CICFlowMeter outputs.
_ALIASES: dict[str, list[str]] = {
    "Destination Port": ["Dst Port"],
    "Total Fwd Packets": ["Total Fwd Packet", "Tot Fwd Pkts"],
    "Total Backward Packets": ["Total Bwd packets", "Total Bwd Packets", "Tot Bwd Pkts"],
    "Total Length of Fwd Packets": ["Total Length of Fwd Packet", "TotLen Fwd Pkts"],
    "Total Length of Bwd Packets": ["Total Length of Bwd Packet", "TotLen Bwd Pkts"],
    "Fwd Packet Length Max": ["Fwd Pkt Len Max"],
    "Fwd Packet Length Min": ["Fwd Pkt Len Min"],
    "Fwd Packet Length Mean": ["Fwd Pkt Len Mean"],
    "Fwd Packet Length Std": ["Fwd Pkt Len Std"],
    "Bwd Packet Length Max": ["Bwd Pkt Len Max"],
    "Bwd Packet Length Min": ["Bwd Pkt Len Min"],
    "Bwd Packet Length Mean": ["Bwd Pkt Len Mean"],
    "Bwd Packet Length Std": ["Bwd Pkt Len Std"],
    "Flow Bytes/s": ["Flow Byts/s"],
    "Flow Packets/s": ["Flow Pkts/s"],
    "Fwd IAT Total": ["Fwd IAT Tot"],
    "Bwd IAT Total": ["Bwd IAT Tot"],
    "Fwd Header Length": ["Fwd Header Len"],
    "Bwd Header Length": ["Bwd Header Len"],
    "Fwd Packets/s": ["Fwd Pkts/s"],
    "Bwd Packets/s": ["Bwd Pkts/s"],
    "Min Packet Length": ["Packet Length Min", "Pkt Len Min"],
    "Max Packet Length": ["Packet Length Max", "Pkt Len Max"],
    "Packet Length Mean": ["Pkt Len Mean"],
    "Packet Length Std": ["Pkt Len Std"],
    "Packet Length Variance": ["Pkt Len Var"],
    "FIN Flag Count": ["FIN Flag Cnt"],
    "SYN Flag Count": ["SYN Flag Cnt"],
    "RST Flag Count": ["RST Flag Cnt"],
    "PSH Flag Count": ["PSH Flag Cnt"],
    "ACK Flag Count": ["ACK Flag Cnt"],
    "URG Flag Count": ["URG Flag Cnt"],
    "CWE Flag Count": ["CWR Flag Count", "CWR Flag Cnt", "CWE Flag Cnt"],
    "ECE Flag Count": ["ECE Flag Cnt"],
    "Average Packet Size": ["Pkt Size Avg"],
    "Avg Fwd Segment Size": ["Fwd Segment Size Avg", "Fwd Seg Size Avg"],
    "Avg Bwd Segment Size": ["Bwd Segment Size Avg", "Bwd Seg Size Avg"],
    "Fwd Avg Bytes/Bulk": ["Fwd Bytes/Bulk Avg", "Fwd Byts/b Avg"],
    "Fwd Avg Packets/Bulk": ["Fwd Packet/Bulk Avg", "Fwd Pkts/b Avg"],
    "Fwd Avg Bulk Rate": ["Fwd Bulk Rate Avg", "Fwd Blk Rate Avg"],
    "Bwd Avg Bytes/Bulk": ["Bwd Bytes/Bulk Avg", "Bwd Byts/b Avg"],
    "Bwd Avg Packets/Bulk": ["Bwd Packet/Bulk Avg", "Bwd Pkts/b Avg"],
    "Bwd Avg Bulk Rate": ["Bwd Bulk Rate Avg", "Bwd Blk Rate Avg"],
    "Subflow Fwd Packets": ["Subflow Fwd Pkts"],
    "Subflow Fwd Bytes": ["Subflow Fwd Byts"],
    "Subflow Bwd Packets": ["Subflow Bwd Pkts"],
    "Subflow Bwd Bytes": ["Subflow Bwd Byts"],
    "Init_Win_bytes_forward": ["FWD Init Win Bytes", "Init Fwd Win Byts", "Init Fwd Win Bytes"],
    "Init_Win_bytes_backward": ["Bwd Init Win Bytes", "Init Bwd Win Byts", "Init Bwd Win Bytes"],
    "act_data_pkt_fwd": ["Fwd Act Data Pkts"],
    "min_seg_size_forward": ["Fwd Seg Size Min"],
}

_META_ALIASES: dict[str, list[str]] = {
    "flow_id": ["Flow ID"],
    "src_ip": ["Src IP", "Source IP"],
    "src_port": ["Src Port", "Source Port"],
    "dst_ip": ["Dst IP", "Destination IP"],
    "protocol": ["Protocol"],
    "timestamp": ["Timestamp"],
}

_TS_FORMATS = ("%d/%m/%Y %I:%M:%S %p", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M")


def _lookup(columns) -> dict[str, str]:
    """normalised name -> actual column name (first occurrence wins)."""
    out: dict[str, str] = {}
    for c in columns:
        out.setdefault(_norm(c), c)
    return out


def resolve_columns(columns) -> dict[str, str]:
    """CIC-IDS2017 feature -> column in the given CSV. Raises if any is missing."""
    have = _lookup(columns)
    mapping, missing = {}, []
    for feat in FEATURES:
        if feat == "Fwd Header Length.1":
            continue
        for cand in [feat] + _ALIASES.get(feat, []):
            if _norm(cand) in have:
                mapping[feat] = have[_norm(cand)]
                break
        else:
            missing.append(feat)
    if missing:
        raise ValueError(f"CICFlowMeter CSV is missing {len(missing)} features: {missing}")
    # V3 wrote Fwd Header Length twice; pandas names the copy "... .1".
    mapping["Fwd Header Length.1"] = have.get(_norm("Fwd Header Length.1"), mapping["Fwd Header Length"])
    return mapping


def parse_timestamp(value) -> float:
    """CICFlowMeter timestamp string -> UNIX epoch seconds (UTC). NaN if unparseable."""
    s = str(value).strip()
    for fmt in _TS_FORMATS:
        try:
            return dt.datetime.strptime(s, fmt).replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError:
            continue
    return float("nan")


def read_cfm_csv(source) -> pd.DataFrame:
    """Read a CICFlowMeter CSV from a path, bytes or str."""
    if isinstance(source, (bytes, bytearray)):
        source = io.BytesIO(source)
    elif isinstance(source, str) and "\n" in source:
        source = io.StringIO(source)
    df = pd.read_csv(source, encoding="latin-1", low_memory=False, skipinitialspace=True)
    df.columns = [str(c).strip() for c in df.columns]
    return df.loc[:, [c for c in df.columns if c and not c.startswith("Unnamed")]]


def to_cic_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """
    78 CIC-IDS2017 feature columns (float64, inf/NaN kept as NaN) plus metadata:
    flow_id, src_ip, src_port, dst_ip, dst_port, protocol, timestamp, ts_epoch.
    """
    mapping = resolve_columns(raw.columns)
    out = pd.DataFrame(index=raw.index)
    for feat in FEATURES:
        out[feat] = pd.to_numeric(raw[mapping[feat]], errors="coerce").astype(np.float64)
    out = out.replace([np.inf, -np.inf], np.nan)

    have = _lookup(raw.columns)
    for key, names in _META_ALIASES.items():
        col = next((have[_norm(n)] for n in names if _norm(n) in have), None)
        out[key] = raw[col].values if col is not None else None
    out["dst_port"] = out["Destination Port"].astype("Int64")
    out["ts_epoch"] = [parse_timestamp(v) for v in out["timestamp"]] if out["timestamp"].notna().any() else np.nan
    return out
