import subprocess
import sys
import time
import os
import requests

# Set stdout to unbuffered to ensure logs appear immediately
sys.stdout.reconfigure(line_buffering=True)

SERVICES = {
    'victim': {'cmd': ['python', 'victim_app.py'], 'port': 6060, 'name': 'VICTIM (Bank Portal)'},
    'app': {'cmd': ['python', 'app.py'], 'port': 5000, 'name': 'BRAIN (Machine Learning)'},
    'proxy': {'cmd': ['python', 'proxy_service.py'], 'port': 5001, 'name': 'PROXY (Sentinel Sensor)'}
}

def check_port(port):
    """Check if port is listening"""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def kill_port_owners():
    """Smart kill that preserves the manager itself"""
    current_pid = os.getpid()
    print(f"🧹 Clearing previous instances (Skipping Manager PID {current_pid})...")
    # Kill all python.exe EXCEPT self
    os.system(f'taskkill /F /IM python.exe /FI "PID ne {current_pid}" >nul 2>&1')
    time.sleep(2)

def start_system():
    kill_port_owners()
    
    procs = []
    
    print("\n🚀 INITIALIZING SENTINEL CYBER DEFENSE SYSTEM 🚀")
    print("=================================================")

    # 1. Start Victim
    print(f"[*] Booting {SERVICES['victim']['name']}...")
    # Use CREATE_NEW_CONSOLE (CreationFlag=16) on Windows to pop distinct windows
    # This allows the user to see the logs of each service visibly
    p_victim = subprocess.Popen(SERVICES['victim']['cmd'], cwd=os.getcwd(), creationflags=subprocess.CREATE_NEW_CONSOLE)
    procs.append(p_victim)
    time.sleep(2)
    
    # 2. Start Brain
    print(f"[*] Booting {SERVICES['app']['name']}...")
    p_app = subprocess.Popen(SERVICES['app']['cmd'], cwd=os.getcwd(), creationflags=subprocess.CREATE_NEW_CONSOLE)
    procs.append(p_app)
    time.sleep(2)
    
    # 3. Start Proxy
    print(f"[*] Booting {SERVICES['proxy']['name']}...")
    p_proxy = subprocess.Popen(SERVICES['proxy']['cmd'], cwd=os.getcwd(), creationflags=subprocess.CREATE_NEW_CONSOLE)
    procs.append(p_proxy)
    time.sleep(2)

    print("\n✅ SYSTEM ONLINE. CHECKING CONNECTIVITY...")
    
    # Check Health
    all_good = True
    for name, svc in SERVICES.items():
        if check_port(svc['port']):
            print(f"   [OK] {svc['name']} active on Port {svc['port']}")
        else:
            print(f"   [FAIL] {svc['name']} NOT responding on Port {svc['port']}")
            all_good = False

    if all_good:
        print("\n[SUCCESS] The Cyber Range is fully operational.")
        print(" -> Access Victim at: http://localhost:6060")
        print(" -> Access Dashboard at: http://localhost:3000")
    else:
        print("\n[WARNING] Some services failed to bind. Check the popup windows for errors.")

    print("\n[RUNNING] Press Ctrl+C to stop all services.")
    
    try:
        while True:
            time.sleep(1)
            # Monitor liveness of shells
            for i, p in enumerate(procs):
                if p.poll() is not None:
                     # One of them closed
                     pass
    except KeyboardInterrupt:
        print("\n🛑 SHUTTING DOWN...")
        for p in procs:
            p.terminate()

if __name__ == "__main__":
    # Ensure templates exist for victim
    if not os.path.exists('templates'):
        os.makedirs('templates', exist_ok=True)
        
    start_system()
