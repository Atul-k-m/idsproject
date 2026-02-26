import subprocess
import time
import sys
import os
import signal

# Configuration
SERVICES = [
    {"name": "Victim Portal", "file": "victim_app.py", "port": 6060},
    {"name": "Sentinel Brain", "file": "app.py", "port": 5000},
    {"name": "IDS Proxy", "file": "proxy_service.py", "port": 5001}
]

processes = []

def log(msg, color="white"):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}")

def start_services():
    log("🚀 Booting Sentinel Cyber Range System...", "green")
    
    # 1. Kill existing python processes (Brute force cleanup for dev env)
    # Caution: This kills ALL python processes. In a personalized env this is safer than leaving zombies.
    if sys.platform == 'win32':
        os.system("taskkill /F /IM python.exe /T")
    
    time.sleep(1)

    # 2. Start Services
    for service in SERVICES:
        log(f"Starting {service['name']} on Port {service['port']}...", "cyan")
        try:
            # Use distinct Popen for each
            p = subprocess.Popen([sys.executable, service['file']], cwd=os.getcwd(), creationflags=subprocess.CREATE_NEW_CONSOLE)
            processes.append(p)
            log(f"✅ {service['name']} Online (PID: {p.pid})", "green")
            time.sleep(2) # Stagger boot
        except Exception as e:
            log(f"❌ Failed to start {service['name']}: {e}", "red")

    log("🔥 SYSTEM FULLY OPERATIONAL", "yellow")
    log("Press Ctrl+C to terminate all services safely.")

    try:
        while True:
            time.sleep(1)
            # Check health
            for p in processes:
                if p.poll() is not None:
                     log(f"⚠️ Warning: A service (PID {p.pid}) has crashed!", "red")
                     # Optional: Restart logic
    except KeyboardInterrupt:
        shutdown()

def shutdown():
    log("\n🛑 Shutting down Sentinel System...", "yellow")
    for p in processes:
        p.terminate()
    sys.exit(0)

if __name__ == "__main__":
    start_services()
