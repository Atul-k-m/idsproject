import requests
import time
import sys

BASE_URL = "http://localhost:5000"

def test_v4():
    print("Testing V4 (Test Suite & Config)...")
    try:
        # 1. Check Config (Sliders)
        print("[Check] /config/features (Traffic Builder setup)...")
        r = requests.get(f"{BASE_URL}/config/features")
        conf = r.json().get('config', [])
        print(f"Received slider config for {len(conf)} features.")
        if conf:
            print(f"First slider: {conf[0]['name']} (Range: {conf[0]['min']}-{conf[0]['max']})")
        
        # 2. Check Test Suite (30 cases)
        print("[Check] /test-suite (30 Cases)...")
        r = requests.get(f"{BASE_URL}/test-suite")
        suite = r.json().get('suite', [])
        print(f"Received {len(suite)} test cases.")
        
        sig_count = len([x for x in suite if x['type'] == 'Signature'])
        ano_count = len([x for x in suite if x['type'] == 'Anomaly'])
        print(f"Signature: {sig_count} (Expected 20)")
        print(f"Anomaly: {ano_count} (Expected 10)")
        
        # 3. Batch Predict on Suite
        print("[Check] Running prediction on suite...")
        r = requests.post(f"{BASE_URL}/batch-predict", json={'batch': suite})
        res = r.json().get('results', [])
        if res:
             print("Prediction Success.")
             print("Sample Result:", res[0]['prediction']['hybrid_summary'])

    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    time.sleep(2)
    test_v4()
