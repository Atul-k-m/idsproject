import requests
import json
import time

PROXY_LOGS = "http://localhost:5001/api/logs"
VICTIM_LOGIN = "http://localhost:6060/login"

def test_direct_logging():
    print(f"[*] Testing direct logging from {VICTIM_LOGIN} to {PROXY_LOGS}")
    
    # 1. Clear logs first if possible
    try:
        requests.post("http://localhost:5001/api/logs/clear", timeout=2)
        print("[+] Logs cleared")
    except:
        pass

    # 2. Trigger direct SQLi attack (bypassing proxy)
    payload = {"username": "' OR '1'='1", "password": "password123"}
    try:
        print(f"[*] Sending direct SQLi attack to victim app...")
        requests.post(VICTIM_LOGIN, json=payload, timeout=5)
        print("[+] Request sent successfully")
    except Exception as e:
        print(f"[-] Failed to send request: {e}")
        return

    # 3. Wait for async reporting
    time.sleep(3)

    # 4. Check logs on proxy
    try:
        print(f"[*] Fetching logs from proxy...")
        res = requests.get(PROXY_LOGS, timeout=5)
        logs = res.json()
        
        direct_entries = [l for l in logs if l.get('source') == 'victim_direct']
        
        print(f"[i] Total log entries: {len(logs)}")
        print(f"[i] Direct log entries: {len(direct_entries)}")
        
        if direct_entries:
            print("[SUCCESS] Direct log entry found!")
            print(json.dumps(direct_entries[-1], indent=2))
        else:
            print("[FAILURE] No direct log entry found.")
            if logs:
                print("Latest entry for context:")
                print(json.dumps(logs[-1], indent=2))
                
    except Exception as e:
        print(f"[-] Failed to fetch logs: {e}")

if __name__ == "__main__":
    test_direct_logging()
