import requests
import time
import sys

BASE_URL = "http://localhost:5000"

def test_final_v3():
    print("Testing Final V3 (Batch & Presets)...")
    try:
        # 1. Force Train (to extract samples if missing)
        # Note: If models exist, /train loads them unless forced. 
        # But we want to ensure 'samples' are in memory.
        print("[Check] /train (Ensure samples loaded)...")
        r = requests.post(f"{BASE_URL}/train")
        print(r.json())
        
        # 2. Get All Samples
        print("[Check] /samples (Get Presets)...")
        res = requests.get(f"{BASE_URL}/samples")
        data = res.json()
        if data['status'] == 'success':
            samples = data['samples']
            print(f"Found {len(samples)} unique attack presets.")
            print(f"Sample Keys: {list(samples.keys())[:5]}...") # print first 5
            
            # 3. Batch Predict
            print("[Check] /batch-predict (Test all presets)...")
            batch_payload = []
            for label, feats in samples.items():
                batch_payload.append({'label': label, 'features': feats})
            
            # Send batch
            start = time.time()
            r = requests.post(f"{BASE_URL}/batch-predict", json={'batch': batch_payload})
            duration = time.time() - start
            print(f"Batch prediction took {duration:.2f}s")
            
            results = r.json().get('results', [])
            print(f"Received {len(results)} results.")
            if results:
                print("First Result:", results[0]['prediction']['hybrid_summary'])

    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    time.sleep(2)
    test_final_v3()
