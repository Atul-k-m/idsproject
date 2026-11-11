"""
Sensor ingest + live detections API (Flask blueprint, mounted on the proxy at :5001).

  POST /api/sensor/flows?sensor=&segment=   body: CICFlowMeter CSV
       -> mapped to the 78 CIC-IDS2017 features (flow_features.py)
       -> scored with the flow models (flow_detector.py)
  POST /api/sensor/alerts                   body: {"alerts": [...rule alerts...], ...}
  POST /api/sensor/heartbeat                body: sensor stats
  GET  /api/sensor/detections?limit=200&alerts_only=1
  POST /api/sensor/clear

Everything is kept in memory (bounded), like the proxy's request log.
"""

from __future__ import annotations

import datetime as dt
import threading
import time
from collections import Counter, deque

from flask import Blueprint, jsonify, request

import flow_detector
import flow_features

sensor_bp = Blueprint("sensor", __name__)

_lock = threading.Lock()
_items: deque = deque(maxlen=3000)        # newest last
_counts = {"flows": 0, "ml_alerts": 0, "rule_alerts": 0, "segments": 0}
_labels: Counter = Counter()              # alert label -> count
_sensors: dict = {}
_models = {"obj": None, "error": None, "loaded_at": None}
_PROTO = {"6": "TCP", "17": "UDP", "TCP": "TCP", "UDP": "UDP"}


def _get_models():
    if _models["obj"] is None and _models["error"] is None:
        try:
            _models["obj"] = flow_detector.load_models()
            _models["loaded_at"] = time.time()
        except Exception as exc:  # models not trained yet
            _models["error"] = f"{type(exc).__name__}: {exc}"
    return _models["obj"]


def _iso(ts) -> str | None:
    try:
        return dt.datetime.fromtimestamp(float(ts), tz=dt.timezone.utc).isoformat()
    except (TypeError, ValueError, OverflowError):
        return None


@sensor_bp.route("/api/sensor/flows", methods=["POST"])
def ingest_flows():
    sensor = request.args.get("sensor", "sensor")
    segment = request.args.get("segment", "")
    body = request.get_data()
    if not body:
        return jsonify({"status": "error", "error": "empty body"}), 400
    try:
        frame = flow_features.to_cic_frame(flow_features.read_cfm_csv(body))
    except Exception as exc:
        return jsonify({"status": "error", "error": str(exc)}), 400

    models = _get_models()
    if models is None:
        return jsonify({"status": "error", "error": f"flow models unavailable: {_models['error']}",
                        "hint": "python eval/train_flow_model.py"}), 503

    scored = flow_detector.score_flows(models, frame)
    scored["packets"] = (scored["Total Fwd Packets"].fillna(0) + scored["Total Backward Packets"].fillna(0)).astype(int)
    cols = ["ts_epoch", "src_ip", "src_port", "dst_ip", "dst_port", "protocol", "packets",
            "rf_label", "rf_conf", "risk", "rf_alert", "hybrid_alert"]
    now = time.time()
    new_items, alerts = [], 0
    for r in scored[cols].to_dict("records"):
        alert = bool(r["rf_alert"] or r["hybrid_alert"])
        alerts += alert
        new_items.append({
            "kind": "flow", "detector": "ml", "sensor": sensor, "segment": segment,
            "time": _iso(r["ts_epoch"]) or _iso(now), "received": now,
            "src": f"{r['src_ip']}:{r['src_port']}", "dst": f"{r['dst_ip']}:{r['dst_port']}",
            "protocol": _PROTO.get(str(r["protocol"]).strip(), str(r["protocol"])),
            "packets": int(r["packets"]),
            "label": str(r["rf_label"]), "confidence": float(r["rf_conf"]), "risk": float(r["risk"]),
            "alert": alert,
        })
    with _lock:
        _items.extend(new_items)
        _counts["flows"] += len(new_items)
        _counts["ml_alerts"] += alerts
        _counts["segments"] += 1
        _labels.update(i["label"] for i in new_items if i["alert"])
    return jsonify({"status": "success", "flows": len(new_items), "alerts": alerts})


@sensor_bp.route("/api/sensor/alerts", methods=["POST"])
def ingest_alerts():
    data = request.get_json(silent=True) or {}
    now = time.time()
    new_items = []
    for a in data.get("alerts", []):
        if a.get("kind") == "arp":
            label, src, dst = "ARP spoofing", f"{a.get('psrc')} is-at {a.get('hwsrc')}", a.get("pdst", "")
        else:
            label, src, dst = "DNS tunnelling", a.get("src", ""), f"{a.get('dst', '')}:53  {a.get('qname', '')[:60]}"
        new_items.append({
            "kind": a.get("kind"), "detector": "rule", "sensor": data.get("sensor", "sensor"),
            "segment": data.get("segment", ""), "time": _iso(a.get("ts")) or _iso(now), "received": now,
            "src": src, "dst": dst, "protocol": "ARP" if a.get("kind") == "arp" else "DNS",
            "packets": 1, "label": label, "confidence": 1.0, "risk": 100.0, "alert": True,
            "reason": a.get("reason", ""),
        })
    with _lock:
        _items.extend(new_items)
        _counts["rule_alerts"] += len(new_items)
        _labels.update(i["label"] for i in new_items)
    return jsonify({"status": "success", "alerts": len(new_items)})


@sensor_bp.route("/api/sensor/heartbeat", methods=["POST"])
def heartbeat():
    data = request.get_json(silent=True) or {}
    with _lock:
        _sensors[data.get("sensor", "sensor")] = {**data, "last_seen": time.time()}
    return jsonify({"status": "success"})


@sensor_bp.route("/api/sensor/detections", methods=["GET"])
def detections():
    limit = max(1, min(int(request.args.get("limit", 200)), 2000))
    alerts_only = request.args.get("alerts_only", "1") not in ("0", "false")
    now = time.time()
    with _lock:
        items = [i for i in _items if i["alert"] or not alerts_only][-limit:][::-1]
        sensors = [{**s, "online": now - s["last_seen"] < 30} for s in _sensors.values()]
        counts = dict(_counts)
        labels = dict(_labels.most_common())
    models = _models["obj"]
    return jsonify({
        "status": "success",
        "sensors": sensors,
        "counts": counts,
        "alert_labels": labels,
        "items": items,
        "models": {
            "loaded": models is not None,
            "error": _models["error"],
            "manifest": models.manifest if models is not None else None,
        },
    })


@sensor_bp.route("/api/sensor/clear", methods=["POST"])
def clear():
    with _lock:
        _items.clear()
        _labels.clear()
        for k in _counts:
            _counts[k] = 0
    return jsonify({"status": "success"})
