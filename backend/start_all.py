import subprocess
import sys
import time
import os
import threading
import signal
import re

# Configuration
SERVICES = [
    {"name": "VICTIM", "cmd": ["python", "-u", "victim_app.py"], "port": 6060, "color": "\033[94m"}, # Blue
    {"name": "BRAIN ", "cmd": ["python", "-u", "app.py"],        "port": 5000, "color": "\033[95m"}, # Magenta
    {"name": "PROXY ", "cmd": ["python", "-u", "proxy_service.py"], "port": 5001, "color": "\033[96m"}, # Cyan
]

RESET_COLOR = "\033[0m"
processes = []

TARGET_PORTS = {5000, 5001, 6060}

def stream_logs(process, name, color):
    """Reads stdout from a subprocess and prints it with a prefix."""
    for line in iter(process.stdout.readline, b''):
        sys.stdout.write(f"{color}[{name}]{RESET_COLOR} {line.decode('utf-8', errors='ignore')}")
        sys.stdout.flush()


def _list_listening_pids_on_target_ports():
    """Return PIDs listening on Sentinel service ports."""
    try:
        out = subprocess.check_output(
            ["netstat", "-ano", "-p", "tcp"],
            text=True,
            stderr=subprocess.DEVNULL,
            encoding="utf-8",
            errors="ignore",
        )
    except Exception:
        return set()

    pids = set()
    for line in out.splitlines():
        if "LISTENING" not in line:
            continue
        # Example: TCP    127.0.0.1:5001   0.0.0.0:0   LISTENING   1234
        m = re.search(r":(\d+)\s+\S+\s+LISTENING\s+(\d+)\s*$", line.strip())
        if not m:
            continue
        port = int(m.group(1))
        pid = int(m.group(2))
        if port in TARGET_PORTS and pid != os.getpid():
            pids.add(pid)
    return pids


def cleanup_existing_services():
    """Kill stale listeners on Sentinel service ports only."""
    stale_pids = _list_listening_pids_on_target_ports()
    if not stale_pids:
        print("[*] No stale Sentinel listeners found.", flush=True)
        return

    print(f"[*] Cleaning stale Sentinel listeners: {sorted(stale_pids)}", flush=True)
    for pid in sorted(stale_pids):
        try:
            subprocess.run(
                ["taskkill", "/F", "/PID", str(pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        except Exception:
            pass
    time.sleep(1.0)

def start_packet_capture():
    """Initialize real-time packet capture for Phase 2 feature extraction."""
    
    # Check if packet capture is explicitly enabled
    if os.environ.get('ENABLE_PACKET_CAPTURE') != '1':
        print("[*] Packet capture DISABLED (requires admin rights)", flush=True)
        print("   To enable: Set environment variable ENABLE_PACKET_CAPTURE=1 and run as admin", flush=True)
        print("   Using sample fallback mode for now", flush=True)
        return
    
    print("[*] Initializing Real-Time Feature Extraction...", flush=True)
    try:
        from feature_extractor import get_feature_extractor
        extractor = get_feature_extractor()
        extractor.start_capture(filter_str="tcp or udp")
        print("[OK] Packet capture started (Real-Time Mode)", flush=True)
        print(f"   Filter: tcp or udp | Timeout: {extractor.flow_timeout}s", flush=True)
    except ImportError:
        print("[WARN] Feature extractor not found - using sample fallback", flush=True)
    except PermissionError:
        print("[WARN] Packet capture requires admin - using sample fallback", flush=True)
        print("   Windows: Install Npcap | Linux: Run with sudo", flush=True)
    except Exception as e:
        print(f"[WARN] Packet capture failed: {e} - using sample fallback", flush=True)

def start_system():
    print(f"\n{'-'*60}", flush=True)
    print(f">> SENTINEL IDS: PRODUCTION STARTUP SEQUENCE", flush=True)
    print(f"{'-'*60}\n", flush=True)
    
    # 1. Cleanup stale listeners on Sentinel ports only
    cleanup_existing_services()

    # 2. Start Packet Capture (non-blocking)
    try:
        start_packet_capture()
    except Exception as e:
        print(f"[WARN] Packet capture initialization error: {e}", flush=True)
    print(flush=True)

    # 3. Start Services
    for svc in SERVICES:
        print(f"[*] Starting {svc['name']} Service...", flush=True)
        
        try:
            # Start Process with pipes
            p = subprocess.Popen(
                svc['cmd'], 
                cwd=os.getcwd(), 
                stdout=subprocess.PIPE, 
                stderr=subprocess.STDOUT, # Merge stderr into stdout
                bufsize=1, 
                creationflags=subprocess.CREATE_NO_WINDOW # Keep it in this terminal
            )
            processes.append(p)
            
            # Start Log Thread
            t = threading.Thread(target=stream_logs, args=(p, svc['name'], svc['color']), daemon=True)
            t.start()
            print(f"[OK] {svc['name']} started (PID: {p.pid})", flush=True)
        except Exception as e:
            print(f"[ERROR] Failed to start {svc['name']}: {e}", flush=True)
        
    print(f"\n{'-'*60}", flush=True)
    print("[OK] SERVICES LAUNCHED. STREAMING LOGS...", flush=True)
    print("   (If you see errors below, they are real python errors)", flush=True)
    print(f"{'-'*60}\n", flush=True)

    try:
        while True:
            time.sleep(1)
            # Check if any died
            for i, p in enumerate(processes):
                if p.poll() is not None:
                    print(f"\n[ERROR] {SERVICES[i]['name']} DIED UNEXPECTEDLY! (Exit Code: {p.returncode})", flush=True)
                    # Restart or just warn?
                    # For now just warn
    except KeyboardInterrupt:
        print("\n[*] SHUTTING DOWN...", flush=True)
        for p in processes:
            p.terminate()

if __name__ == "__main__":
    start_system()
    
