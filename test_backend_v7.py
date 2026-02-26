import requests
import time

BASE_URL = "http://localhost:5000"

def test_v7():
    print("Testing V7 Analytics...")
    try:
        r = requests.get(f"{BASE_URL}/metrics")
        metrics = r.json().get('metrics', {})
        
        # 1. RF Detailed Stats
        rf_dets = metrics.get('Random Forest', {}).get('detailed', [])
        print(f"RF Per-Class Stats Available: {len(rf_dets) > 0}")
        if rf_dets:
            print(f"First Class: {rf_dets[0]}")
            
        # 2. ISO Histogram
        iso_dist = metrics.get('Isolation Forest', {}).get('distribution', {})
        benign = iso_dist.get('benign', [])
        attack = iso_dist.get('attack', [])
        print(f"ISO Histograms - Benign Buckets: {len(benign)}, Attack Buckets: {len(attack)}")
        
        if len(rf_dets) > 0 and len(benign) > 0:
            print("PASS: Rich analytics data present.")
        else:
            print("FAIL: Missing analytics data.")

    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    test_v7()
