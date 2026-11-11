"""
End-to-end plumbing: CICFlowMeter-V4-style CSV -> /api/sensor/flows -> flow models.

Uses 45 real CIC-IDS2017 rows (3 per class) renamed to the V4 header, so a
column swap anywhere in the mapping shows up as wrong labels. These rows are
in the deployable model's training data: this checks plumbing, not accuracy.
"""

import io
import os
import sys

import pandas as pd
import pytest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

flask = pytest.importorskip("flask")
import flow_detector  # noqa: E402
from flow_features import resolve_columns  # noqa: E402
from test_flow_features import V4_HEADER  # noqa: E402

MODELS_PRESENT = os.path.exists(os.path.join(flow_detector.DEFAULT_MODEL_DIR, "rf.joblib"))


def v4_csv_from_cic_rows(df: pd.DataFrame) -> bytes:
    mapping = resolve_columns(V4_HEADER)            # CIC name -> V4 name
    out = pd.DataFrame(index=df.index)
    for v4 in V4_HEADER:
        out[v4] = 0
    for cic, v4 in mapping.items():
        if cic != "Fwd Header Length.1":
            out[v4] = df[cic].values
    out["Src IP"] = "172.28.0.66"
    out["Dst IP"] = "172.28.0.10"
    out["Src Port"] = 40000
    out["Protocol"] = 6
    out["Timestamp"] = "11/11/2026 08:15:30 PM"
    out["Flow ID"] = "x"
    out["Label"] = "NeedManualLabel"
    buf = io.StringIO()
    out.to_csv(buf, index=False)
    return buf.getvalue().encode()


@pytest.mark.skipif(not MODELS_PRESENT, reason="run eval/train_flow_model.py first")
def test_ingest_scores_real_rows_with_the_right_labels():
    from sensor_api import sensor_bp

    app = flask.Flask(__name__)
    app.register_blueprint(sensor_bp)
    client = app.test_client()
    rows = pd.read_csv(os.path.join(HERE, "fixtures", "cicids2017_sample_rows.csv"))

    client.post("/api/sensor/clear")
    res = client.post("/api/sensor/flows?sensor=test&segment=s1", data=v4_csv_from_cic_rows(rows),
                      content_type="text/csv")
    assert res.status_code == 200, res.get_json()
    assert res.get_json()["flows"] == len(rows)

    items = client.get("/api/sensor/detections?alerts_only=0&limit=2000").get_json()["items"][::-1]
    predicted = [i["label"] for i in items]
    truth = rows["Label"].tolist()
    agree = sum(p == t for p, t in zip(predicted, truth))
    assert agree >= 0.8 * len(rows), list(zip(truth, predicted))
    assert items[0]["dst"] == f"172.28.0.10:{int(rows['Destination Port'].iloc[0])}"


def test_ingest_rejects_csv_with_missing_columns():
    from sensor_api import sensor_bp

    app = flask.Flask(__name__)
    app.register_blueprint(sensor_bp)
    res = app.test_client().post("/api/sensor/flows", data=b"Flow ID,Dst Port\nx,80\n", content_type="text/csv")
    assert res.status_code == 400
    assert "missing" in res.get_json()["error"]


def test_rule_alerts_show_up_as_detections():
    from sensor_api import sensor_bp

    app = flask.Flask(__name__)
    app.register_blueprint(sensor_bp)
    client = app.test_client()
    client.post("/api/sensor/clear")
    client.post("/api/sensor/alerts", json={"sensor": "t", "segment": "s", "alerts": [
        {"kind": "arp", "ts": 1.0, "psrc": "172.28.0.20", "hwsrc": "02:42:ac:1c:00:42", "pdst": "172.28.0.10",
         "flagged": True, "reason": "A1"},
        {"kind": "dns", "ts": 2.0, "src": "172.28.0.10", "dst": "172.28.0.66", "qname": "0.abc.t.exfil.lab",
         "flagged": True, "reason": "D2"},
    ]})
    data = client.get("/api/sensor/detections").get_json()
    assert [i["label"] for i in data["items"]] == ["DNS tunnelling", "ARP spoofing"]
    assert data["counts"]["rule_alerts"] == 2
