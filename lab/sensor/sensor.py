"""
Sentinel lab sensor.

  tcpdump (rotating 15 s segments on the lab NIC)
    -> CICFlowMeter (Java, offline mode) per finished segment
    -> POST the flow CSV to the Sentinel backend, which maps it to the 78
       CIC-IDS2017 features and scores it with the flow models
    -> ARP-spoof and DNS-tunnel packet rules over the same segment
    -> POST rule alerts

Live flows are cut at segment boundaries (a 60 s slowloris connection becomes
four 15 s flows). The evaluation numbers come from a separate whole-run
capture (capture.sh) converted in one pass, not from these segments.
"""

from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rules import PacketRules, process_pcap  # noqa: E402

LAB_IP = os.environ.get("LAB_IP", "172.28.0.5")
INGEST_URL = os.environ.get("INGEST_URL", "http://host.docker.internal:5001/api/sensor/ingest")
BASE_URL = INGEST_URL.rsplit("/", 1)[0]
SEGMENT_SECONDS = int(os.environ.get("SEGMENT_SECONDS", "15"))
SENSOR_ID = os.environ.get("SENSOR_ID", "lab-sensor-1")
WORK = "/work/live"
MAX_POST_BYTES = 4_000_000

rules = PacketRules()
stats = {"segments": 0, "flows": 0, "rule_alerts": 0, "post_errors": 0, "started": time.time()}


def log(msg: str) -> None:
    print(f"[sensor {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def lab_iface() -> str:
    out = subprocess.run(["ip", "-o", "-4", "addr", "show"], capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        m = re.match(r"\d+:\s+(\S+)\s+inet\s+(\S+)/", line)
        if m and m.group(2) == LAB_IP:
            return m.group(1).split("@")[0]
    raise SystemExit(f"no interface has {LAB_IP}: {out}")


def post(path: str, body: bytes, content_type: str) -> bool:
    req = urllib.request.Request(BASE_URL + path, data=body, method="POST",
                                 headers={"Content-Type": content_type})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                resp.read()
            return True
        except (urllib.error.URLError, OSError) as exc:
            if attempt == 2:
                stats["post_errors"] += 1
                log(f"POST {path} failed: {exc}")
            time.sleep(1 + attempt)
    return False


def post_json(path: str, payload: dict) -> bool:
    return post(path, json.dumps(payload).encode(), "application/json")


def post_flow_csv(csv_path: str, segment: str) -> int:
    with open(csv_path, "rb") as fh:
        lines = fh.read().splitlines(keepends=True)
    if len(lines) < 2:
        return 0
    header, rows = lines[0], lines[1:]
    chunk, size, sent = [], 0, 0
    for row in rows + [None]:
        if row is not None:
            chunk.append(row)
            size += len(row)
        if chunk and (row is None or size >= MAX_POST_BYTES):
            q = f"/flows?sensor={SENSOR_ID}&segment={segment}"
            if post(q, header + b"".join(chunk), "text/csv"):
                sent += len(chunk)
            chunk, size = [], 0
    return sent


def process_segment(pcap: str) -> None:
    seg = os.path.basename(pcap)
    out_dir = os.path.join(WORK, "flows")
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    res = subprocess.run(["cfm", pcap, out_dir], capture_output=True, text=True, timeout=600)
    csv_path = os.path.join(out_dir, seg + "_Flow.csv")
    flows = post_flow_csv(csv_path, seg) if os.path.exists(csv_path) else 0
    if not os.path.exists(csv_path):
        log(f"{seg}: CICFlowMeter wrote no CSV: {res.stdout[-300:]} {res.stderr[-300:]}")

    records = process_pcap(pcap, rules)
    alerts = [r for r in records if r["flagged"]]
    post_json("/alerts", {
        "sensor": SENSOR_ID, "segment": seg, "alerts": alerts[:500],
        "arp_packets": sum(r["kind"] == "arp" for r in records),
        "dns_queries": sum(r["kind"] == "dns" for r in records),
    })
    stats["segments"] += 1
    stats["flows"] += flows
    stats["rule_alerts"] += len(alerts)
    log(f"{seg}: {flows} flows, {len(alerts)} rule alerts ({time.time() - t0:.1f}s)")
    for p in (pcap, csv_path):
        try:
            os.remove(p)
        except OSError:
            pass


def main() -> None:
    os.makedirs(WORK, exist_ok=True)
    iface = lab_iface()
    with open("/run/sensor_iface", "w") as fh:
        fh.write(iface)
    cmd = ["tcpdump", "-i", iface, "-n", "-s", "0", "-U", "-Z", "root", "-G", str(SEGMENT_SECONDS),
           "-w", os.path.join(WORK, "seg-%Y%m%d-%H%M%S.pcap"), f"not host {LAB_IP}"]
    log(f"capturing on {iface} in {SEGMENT_SECONDS}s segments -> {BASE_URL}")
    tcpdump = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    last_beat = 0.0
    while True:
        if tcpdump.poll() is not None:
            raise SystemExit("tcpdump exited")
        segments = sorted(glob.glob(os.path.join(WORK, "seg-*.pcap")))
        for pcap in segments[:-1]:           # the newest file is still being written
            try:
                process_segment(pcap)
            except Exception as exc:          # keep the sensor alive
                log(f"{os.path.basename(pcap)}: {exc}")
                os.remove(pcap)
        if time.time() - last_beat > 10:
            post_json("/heartbeat", {"sensor": SENSOR_ID, "iface": iface,
                                     "segment_seconds": SEGMENT_SECONDS, **stats})
            last_beat = time.time()
        time.sleep(2)


if __name__ == "__main__":
    main()
