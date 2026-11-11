"""Ground-truth labelling of lab flows."""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lab_eval import label_flows  # noqa: E402

META = {"hosts": {"attacker": "172.28.0.66", "victim": "172.28.0.10", "client": "172.28.0.20", "sensor": "172.28.0.5"}}
SCHED = [{"name": "portscan", "start": 100.0, "end": 140.0}, {"name": "synflood", "start": 160.0, "end": 180.0}]


def test_labels_follow_topology_and_schedule():
    f = pd.DataFrame({
        "src_ip": ["172.28.0.66", "172.28.0.66", "172.28.0.20", "172.28.0.10", "172.28.0.66", "10.0.0.9", "172.28.0.10"],
        "dst_ip": ["172.28.0.10", "172.28.0.10", "172.28.0.10", "172.28.0.20", "172.28.0.10", "172.28.0.10", "172.28.0.66"],
        "ts_epoch": [101.0, 150.0, 120.0, 165.0, 50.0, 120.0, 159.0],
    })
    assert label_flows(f, META, SCHED).tolist() == [
        "portscan",              # during the scan
        "portscan",              # straggler after the scan, before the next attack
        "BENIGN", "BENIGN",      # client <-> victim, even during an attack
        "attacker-unscheduled",  # attacker traffic before any attack started
        "other",                 # unknown host
        "synflood",              # within the 2 s start slack of the flood
    ]
