"""
capture_helper.py — Elevated Packet Capture Helper
====================================================
This script MUST be run as Administrator (it is launched via UAC elevation).
It starts Scapy/Npcap packet capture on the loopback + default interface,
extracts CIC-IDS2017 flow features, and writes live status to capture_status.json.

The main proxy_service.py (non-elevated) reads capture_status.json to report
capture state back to the frontend.

DO NOT import this from proxy_service — it is a standalone process.
"""

import sys
import os
import json
import time
import signal
import threading

# Write status alongside this file so proxy can find it
SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
STATUS_FILE = os.path.join(SCRIPT_DIR, "capture_status.json")
STOP_FILE   = os.path.join(SCRIPT_DIR, "capture_stop.signal")

# ── Status helpers ─────────────────────────────────────────────────────────────

def write_status(running: bool, msg: str, flows: int = 0, packets: int = 0,
                 rate: float = 0.0, error: str = ""):
    data = {
        "running":  running,
        "message":  msg,
        "flows":    flows,
        "packets":  packets,
        "rate_fps": round(rate, 1),  # flows per second
        "error":    error,
        "pid":      os.getpid(),
        "updated":  time.time(),
    }
    try:
        with open(STATUS_FILE, "w") as f:
            json.dump(data, f)
    except Exception:
        pass


def should_stop() -> bool:
    return os.path.exists(STOP_FILE)


def cleanup():
    """Remove stop signal on exit and mark not running."""
    write_status(False, "Capture stopped", 0, 0, 0.0)
    if os.path.exists(STOP_FILE):
        try:
            os.remove(STOP_FILE)
        except Exception:
            pass


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    # Remove stale stop signal
    if os.path.exists(STOP_FILE):
        os.remove(STOP_FILE)

    # Write IMMEDIATE status — proxy reads this right away so the frontend
    # sees "Admin process started" rather than sitting at "Requesting admin..."
    write_status(False, "Admin process started — checking requirements...")
    print("[CAPTURE] Sentinel IDS — Elevated Packet Capture Helper")
    print(f"[CAPTURE] PID: {os.getpid()}")
    print(f"[CAPTURE] Status file: {STATUS_FILE}")

    # ── Check admin ────────────────────────────────────────────────────────────
    import ctypes
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        is_admin = False

    if not is_admin:
        msg = "Not running as administrator. UAC elevation may have failed."
        print(f"[CAPTURE] ERROR: {msg}")
        write_status(False, msg, error="not_admin")
        sys.exit(1)

    print("[CAPTURE] Admin rights confirmed ✓")

    # ── Check Npcap ────────────────────────────────────────────────────────────
    npcap_paths = [
        r"C:\Windows\System32\Npcap",
        r"C:\Windows\SysWOW64\Npcap",
        r"C:\Program Files\Npcap",
    ]
    npcap_found = any(os.path.isdir(p) for p in npcap_paths)
    if not npcap_found:
        msg = "Npcap not found. Install from https://npcap.com"
        print(f"[CAPTURE] ERROR: {msg}")
        write_status(False, msg, error="npcap_missing")
        sys.exit(1)

    print("[CAPTURE] Npcap found ✓")

    # ── Import Scapy ───────────────────────────────────────────────────────────
    try:
        write_status(False, "Loading Scapy...")
        from scapy.all import sniff, IP, TCP, UDP
        print("[CAPTURE] Scapy loaded ✓")
    except ImportError as e:
        msg = f"Scapy import failed: {e}"
        print(f"[CAPTURE] ERROR: {msg}")
        write_status(False, msg, error="scapy_missing")
        sys.exit(1)

    # ── Import feature extractor ───────────────────────────────────────────────
    try:
        sys.path.insert(0, SCRIPT_DIR)
        from feature_extractor import get_feature_extractor
        extractor = get_feature_extractor()
        print("[CAPTURE] Feature extractor ready ✓")
    except Exception as e:
        msg = f"Feature extractor failed: {e}"
        print(f"[CAPTURE] ERROR: {msg}")
        write_status(False, msg, error="extractor_error")
        sys.exit(1)

    # ── Start capture ──────────────────────────────────────────────────────────
    # Use 'tcp or udp' so loopback (127.0.0.1) is captured on Windows.
    # The old 'ip' filter missed \Device\NPF_Loopback — now we capture everything.
    try:
        write_status(True, "Starting capture...", 0, 0, 0.0)
        extractor.start_capture(filter_str="tcp or udp")
        print("[CAPTURE] Capture thread started ✓")
    except PermissionError as e:
        msg = f"Permission error: {e}"
        print(f"[CAPTURE] ERROR: {msg}")
        write_status(False, msg, error="permission")
        sys.exit(1)
    except Exception as e:
        msg = f"Capture start failed: {e}"
        print(f"[CAPTURE] ERROR: {msg}")
        write_status(False, msg, error=str(e))
        sys.exit(1)

    # ── Stats loop ─────────────────────────────────────────────────────────────
    # Update status every second, compute a flow rate.
    # Also runs a 20 s watchdog on first iteration — if extractor never sees
    # a packet, we report that clearly rather than showing "0 flows" forever.
    previous_flows = 0
    total_packets  = 0
    started_at     = time.time()
    first_flow_seen = False
    print("[CAPTURE] Running — press Ctrl+C or write stop signal to stop")

    signal.signal(signal.SIGINT,  lambda *_: setattr(extractor, 'is_running', False))
    signal.signal(signal.SIGTERM, lambda *_: setattr(extractor, 'is_running', False))

    try:
        while extractor.is_running and not should_stop():
            time.sleep(1)
            current_flows  = extractor.get_flow_count()
            flow_rate      = abs(current_flows - previous_flows)
            previous_flows = current_flows

            if current_flows > 0:
                first_flow_seen = True

            # 20-second watchdog: warn if no packets captured yet
            elapsed = time.time() - started_at
            if not first_flow_seen and elapsed > 20:
                watchdog_msg = (
                    f"Capture running for {elapsed:.0f}s but 0 flows seen. "
                    "Check that Npcap loopback driver is installed (npcap.com → "
                    "enable 'Support loopback traffic' during install)."
                )
                print(f"[CAPTURE] WARNING: {watchdog_msg}")
                write_status(
                    True,  # still running — don't stop
                    watchdog_msg,
                    flows=0, packets=0, rate=0.0,
                )
                first_flow_seen = True  # only warn once
                continue

            # Approximate packet count from flow data
            try:
                all_flows = extractor.get_all_flows_features()
                total_packets = sum(
                    int(feats[1]) + int(feats[2])  # fwd_pkts + bwd_pkts
                    for feats in all_flows.values()
                    if feats and len(feats) >= 3
                )
            except Exception:
                pass

            write_status(
                True,
                f"Capturing — {current_flows} active flows",
                flows=current_flows,
                packets=total_packets,
                rate=flow_rate,
            )
            print(f"[CAPTURE] flows={current_flows} new_fps={flow_rate} pkts={total_packets}")

    except Exception as e:
        print(f"[CAPTURE] Stats loop error: {e}")
    finally:
        extractor.stop_capture()
        cleanup()
        print("[CAPTURE] Helper exited cleanly.")


if __name__ == "__main__":
    main()
