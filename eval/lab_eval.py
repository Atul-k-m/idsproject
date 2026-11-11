"""
Evaluate the flow models and packet rules on one Docker-lab run.

Input: a run directory written by lab/run_lab.py
  meta.json                   hosts, MACs, capture window
  schedule.json               each attack's start/end (container clock)
  capture.pcap_Flow.csv       CICFlowMeter output for the whole-run capture
  rules.jsonl                 ARP/DNS rule records for the same capture

Ground truth comes from the lab topology, not from the detector:
  * a flow that involves the attacker's IP belongs to the attack that was
    running (the most recent one started at or before the flow's first packet;
    the attacker sends nothing else). The DNS tunnel's flows are victim<->attacker.
  * a flow between the client and the victim is benign.
  * anything else (none expected) is reported and left out.

Output: <run>/metrics.json, <run>/scored_flows.csv.gz, eval/results/lab_<run>.json

    python eval/lab_eval.py lab/runs/<run_id>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
from flow_detector import BENIGN, DEFAULT_MODEL_DIR, load_models, score_flows  # noqa: E402
from flow_features import read_cfm_csv, to_cic_frame  # noqa: E402

START_SLACK = 2.0    # CICFlowMeter timestamps have 1-second resolution
QUIET_MARGIN = 10.0  # benign flows this close to an attack window are not "quiet"


def label_flows(frame: pd.DataFrame, meta: dict, schedule: list[dict]) -> pd.Series:
    A, V, C = meta["hosts"]["attacker"], meta["hosts"]["victim"], meta["hosts"]["client"]
    src, dst = frame["src_ip"].astype(str), frame["dst_ip"].astype(str)
    ts = frame["ts_epoch"].to_numpy(dtype=float)
    sched = sorted(schedule, key=lambda s: s["start"])
    starts = np.array([s["start"] - START_SLACK for s in sched])
    idx = np.searchsorted(starts, ts, side="right") - 1

    labels = np.full(len(frame), "other", dtype=object)
    involves_attacker = ((src == A) | (dst == A)).to_numpy()
    for i in np.where(involves_attacker)[0]:
        labels[i] = sched[idx[i]]["name"] if idx[i] >= 0 else "attacker-unscheduled"
    benign = (((src == C) & (dst == V)) | ((src == V) & (dst == C))).to_numpy()
    labels[benign & ~involves_attacker] = BENIGN
    return pd.Series(labels, index=frame.index, name="truth")


def rate(n: int, d: int) -> float | None:
    return round(n / d, 4) if d else None


def flow_metrics(scored: pd.DataFrame, schedule: list[dict]) -> dict:
    out: dict = {"attacks": {}, "benign": {}}
    for s in schedule:
        m = scored["truth"] == s["name"]
        n = int(m.sum())
        rf = int(scored.loc[m, "rf_alert"].sum())
        hy = int(scored.loc[m, "hybrid_alert"].sum())
        out["attacks"][s["name"]] = {
            "flows": n,
            "rf_detected": rf, "rf_detection_rate": rate(rf, n),
            "hybrid_detected": hy, "hybrid_detection_rate": rate(hy, n),
            "rf_predicted": dict(Counter(scored.loc[m, "rf_label"]).most_common(6)),
            "seconds": s["seconds"],
        }
    windows = [(s["start"] - QUIET_MARGIN, s["end"] + QUIET_MARGIN) for s in schedule]
    ts = scored["ts_epoch"].to_numpy(dtype=float)
    in_window = np.zeros(len(scored), dtype=bool)
    for a, b in windows:
        in_window |= (ts >= a) & (ts <= b)
    for name, mask in (("all", scored["truth"] == BENIGN),
                       ("quiet", (scored["truth"] == BENIGN) & ~in_window),
                       ("during_attacks", (scored["truth"] == BENIGN) & in_window)):
        n = int(mask.sum())
        rf = int(scored.loc[mask, "rf_alert"].sum())
        hy = int(scored.loc[mask, "hybrid_alert"].sum())
        out["benign"][name] = {
            "flows": n, "rf_false_positives": rf, "rf_false_positive_rate": rate(rf, n),
            "hybrid_false_positives": hy, "hybrid_false_positive_rate": rate(hy, n),
            "rf_false_positive_labels": dict(Counter(scored.loc[mask & scored["rf_alert"], "rf_label"]).most_common(6)),
        }
    out["excluded"] = {k: int(v) for k, v in scored["truth"].value_counts().items()
                       if k not in {BENIGN, *(s["name"] for s in schedule)}}
    return out


def rule_metrics(records: list[dict], meta: dict, schedule: list[dict]) -> dict:
    A, V, C = meta["hosts"]["attacker"], meta["hosts"]["victim"], meta["hosts"]["client"]
    amac = meta["macs"]["attacker"]
    arp = [r for r in records if r["kind"] == "arp"]
    dns = [r for r in records if r["kind"] == "dns"]

    spoofed = [r for r in arp if r["hwsrc"] == amac and r["psrc"] not in (A, "0.0.0.0")]
    restore = [r for r in arp if r["eth_src"] == amac and r["hwsrc"] != amac]   # arpspoof re-ARP on exit
    honest = [r for r in arp if r["eth_src"] != amac and r["hwsrc"] != amac]
    attacker_own = [r for r in arp if r["hwsrc"] == amac and r["psrc"] == A]

    tunnel = [r for r in dns if r["src"] == V and r["dst"] == A]
    benign_q = [r for r in dns if r["src"] == C and r["dst"] == V]

    def cnt(rs):
        return sum(r["flagged"] for r in rs)

    return {
        "arp_spoof": {
            "spoofed_packets": len(spoofed), "detected": cnt(spoofed), "detection_rate": rate(cnt(spoofed), len(spoofed)),
            "benign_arp_packets": len(honest), "false_positives": cnt(honest),
            "false_positive_rate": rate(cnt(honest), len(honest)),
            "attacker_restore_packets": len(restore), "restore_flagged": cnt(restore),
            "attacker_own_arp_packets": len(attacker_own), "attacker_own_flagged": cnt(attacker_own),
        },
        "dns_tunnel": {
            "tunnel_queries": len(tunnel), "detected": cnt(tunnel), "detection_rate": rate(cnt(tunnel), len(tunnel)),
            "benign_queries": len(benign_q), "false_positives": cnt(benign_q),
            "false_positive_rate": rate(cnt(benign_q), len(benign_q)),
            "first_detection_after_queries": next((i + 1 for i, r in enumerate(tunnel) if r["flagged"]), None),
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--model-dir", default=DEFAULT_MODEL_DIR)
    args = ap.parse_args()
    run = os.path.abspath(args.run_dir)

    with open(os.path.join(run, "meta.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    with open(os.path.join(run, "schedule.json"), encoding="utf-8") as fh:
        schedule = json.load(fh)

    frame = to_cic_frame(read_cfm_csv(os.path.join(run, "capture.pcap_Flow.csv")))
    frame["truth"] = label_flows(frame, meta, schedule)
    models = load_models(args.model_dir)
    scored = score_flows(models, frame)

    records = []
    rules_path = os.path.join(run, "rules.jsonl")
    if os.path.exists(rules_path):
        with open(rules_path, encoding="utf-8") as fh:
            records = [json.loads(line) for line in fh if line.strip()]

    metrics = {
        "run_id": meta["run_id"],
        "quick": meta.get("quick", False),
        "model": models.manifest.get("model"),
        "model_training_rows": models.manifest.get("training_rows"),
        "total_flows": int(len(scored)),
        "capture_seconds": round(meta["capture_end"] - meta["capture_start"], 1),
        "flows": flow_metrics(scored, schedule),
        "rules": rule_metrics(records, meta, schedule) if records else None,
        "arp_cache_evidence": next(({k: v for k, v in s.items() if "neigh" in k or "poisoned" in k}
                                    for s in schedule if s["name"] == "arp_spoof"), None),
    }
    with open(os.path.join(run, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)
    os.makedirs(os.path.join(ROOT, "eval", "results"), exist_ok=True)
    with open(os.path.join(ROOT, "eval", "results", f"lab_{meta['run_id']}.json"), "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)
    keep = ["ts_epoch", "src_ip", "src_port", "dst_ip", "dst_port", "protocol", "truth",
            "rf_label", "rf_conf", "iso_raw", "risk", "rf_alert", "hybrid_alert",
            "Flow Duration", "Total Fwd Packets", "Total Backward Packets"]
    scored[keep].to_csv(os.path.join(run, "scored_flows.csv.gz"), index=False, compression="gzip")

    print(f"\nrun {meta['run_id']}: {len(scored):,} flows")
    print(f"{'attack':16s} {'flows':>7s} {'RF det':>8s} {'hybrid':>8s}  top RF labels")
    for name, m in metrics["flows"]["attacks"].items():
        print(f"{name:16s} {m['flows']:7d} {m['rf_detection_rate'] or 0:8.1%} {m['hybrid_detection_rate'] or 0:8.1%}  {m['rf_predicted']}")
    for name, b in metrics["flows"]["benign"].items():
        print(f"benign/{name:9s} {b['flows']:7d} RF FPR {b['rf_false_positive_rate'] or 0:.2%}  hybrid FPR {b['hybrid_false_positive_rate'] or 0:.2%}")
    if metrics["rules"]:
        a, d = metrics["rules"]["arp_spoof"], metrics["rules"]["dns_tunnel"]
        print(f"ARP rule: {a['detected']}/{a['spoofed_packets']} spoofed packets, {a['false_positives']}/{a['benign_arp_packets']} benign flagged")
        print(f"DNS rule: {d['detected']}/{d['tunnel_queries']} tunnel queries, {d['false_positives']}/{d['benign_queries']} benign flagged")
    print(f"excluded flows: {metrics['flows']['excluded']}")


if __name__ == "__main__":
    main()
