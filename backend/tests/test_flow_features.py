"""CICFlowMeter-V4 CSV -> 78 CIC-IDS2017 features."""

import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from flow_detector import FEATURES  # noqa: E402
from flow_features import parse_timestamp, read_cfm_csv, resolve_columns, to_cic_frame  # noqa: E402

# Header exactly as CICFlowMeter-V4 (ahlashkari/CICFlowMeter, FlowFeature.getHeader) writes it.
V4_HEADER = (
    "Flow ID,Src IP,Src Port,Dst IP,Dst Port,Protocol,Timestamp,Flow Duration,Total Fwd Packet,"
    "Total Bwd packets,Total Length of Fwd Packet,Total Length of Bwd Packet,Fwd Packet Length Max,"
    "Fwd Packet Length Min,Fwd Packet Length Mean,Fwd Packet Length Std,Bwd Packet Length Max,"
    "Bwd Packet Length Min,Bwd Packet Length Mean,Bwd Packet Length Std,Flow Bytes/s,Flow Packets/s,"
    "Flow IAT Mean,Flow IAT Std,Flow IAT Max,Flow IAT Min,Fwd IAT Total,Fwd IAT Mean,Fwd IAT Std,"
    "Fwd IAT Max,Fwd IAT Min,Bwd IAT Total,Bwd IAT Mean,Bwd IAT Std,Bwd IAT Max,Bwd IAT Min,"
    "Fwd PSH Flags,Bwd PSH Flags,Fwd URG Flags,Bwd URG Flags,Fwd Header Length,Bwd Header Length,"
    "Fwd Packets/s,Bwd Packets/s,Packet Length Min,Packet Length Max,Packet Length Mean,"
    "Packet Length Std,Packet Length Variance,FIN Flag Count,SYN Flag Count,RST Flag Count,"
    "PSH Flag Count,ACK Flag Count,URG Flag Count,CWR Flag Count,ECE Flag Count,Down/Up Ratio,"
    "Average Packet Size,Fwd Segment Size Avg,Bwd Segment Size Avg,Fwd Bytes/Bulk Avg,"
    "Fwd Packet/Bulk Avg,Fwd Bulk Rate Avg,Bwd Bytes/Bulk Avg,Bwd Packet/Bulk Avg,Bwd Bulk Rate Avg,"
    "Subflow Fwd Packets,Subflow Fwd Bytes,Subflow Bwd Packets,Subflow Bwd Bytes,FWD Init Win Bytes,"
    "Bwd Init Win Bytes,Fwd Act Data Pkts,Fwd Seg Size Min,Active Mean,Active Std,Active Max,"
    "Active Min,Idle Mean,Idle Std,Idle Max,Idle Min,Label"
).split(",")


def v4_csv(rows: int = 2) -> str:
    lines = [",".join(V4_HEADER)]
    for i in range(rows):
        vals = [f"172.28.0.66-172.28.0.10-4000{i}-22-6", "172.28.0.66", f"4000{i}", "172.28.0.10", "22", "6",
                "11/11/2026 08:15:30 PM"]
        vals += [str(100 + i * 1000 + j) for j in range(len(V4_HEADER) - 8)]
        vals.append("NeedManualLabel")
        lines.append(",".join(vals))
    return "\n".join(lines) + "\n"


def test_header_has_84_columns():
    # 85 enum entries in FlowFeature.java minus #62, the duplicate Fwd Header Length V3 wrote.
    assert len(V4_HEADER) == 84


def test_every_cic_feature_maps_from_v4():
    mapping = resolve_columns(V4_HEADER)
    assert set(mapping) == set(FEATURES)
    assert mapping["Destination Port"] == "Dst Port"
    assert mapping["Total Backward Packets"] == "Total Bwd packets"
    assert mapping["Min Packet Length"] == "Packet Length Min"
    assert mapping["CWE Flag Count"] == "CWR Flag Count"
    assert mapping["Init_Win_bytes_forward"] == "FWD Init Win Bytes"
    assert mapping["min_seg_size_forward"] == "Fwd Seg Size Min"
    assert mapping["Fwd Header Length.1"] == "Fwd Header Length"


def test_v3_names_map_to_themselves():
    assert resolve_columns(FEATURES) == {f: f for f in FEATURES}


def test_to_cic_frame_values_and_metadata():
    frame = to_cic_frame(read_cfm_csv(v4_csv().encode()))
    assert list(frame.columns[:78]) == FEATURES
    assert frame["Destination Port"].tolist() == [22, 22]
    assert frame["Flow Duration"].iloc[0] == 100          # first numeric value after Timestamp
    assert frame["Total Fwd Packets"].iloc[0] == 101
    assert (frame["Fwd Header Length.1"] == frame["Fwd Header Length"]).all()
    assert frame["src_ip"].tolist() == ["172.28.0.66", "172.28.0.66"]
    assert frame["ts_epoch"].iloc[0] == pd.Timestamp("2026-11-11 20:15:30", tz="UTC").timestamp()


def test_infinite_values_become_nan():
    csv = v4_csv(1).replace(",100,", ",Infinity,", 1)
    frame = to_cic_frame(read_cfm_csv(csv.encode()))
    assert np.isnan(frame["Flow Duration"].iloc[0])


def test_missing_feature_raises():
    header = [h for h in V4_HEADER if h != "Fwd Seg Size Min"]
    with pytest.raises(ValueError, match="min_seg_size_forward"):
        resolve_columns(header)


def test_timestamp_formats():
    assert parse_timestamp("11/11/2026 12:00:01 AM") == pd.Timestamp("2026-11-11 00:00:01", tz="UTC").timestamp()
    assert parse_timestamp("2026-11-11 00:00:01") == pd.Timestamp("2026-11-11 00:00:01", tz="UTC").timestamp()
    assert np.isnan(parse_timestamp("not a time"))
