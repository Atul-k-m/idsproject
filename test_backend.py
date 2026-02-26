import requests
import time
import sys

BASE_URL = "http://localhost:5000"

def test_backend():
    print("Testing Backend...")
    try:
        # 1. Health
        print("Checking /health...")
        r = requests.get(f"{BASE_URL}/health")
        print(r.json())
        
        # 2. Train
        print("Triggering /train (this might take a while for KDD download)...")
        r = requests.post(f"{BASE_URL}/train")
        print("Train response:", r.json())
        
        # 3. Metrics
        print("Checking /metrics...")
        r = requests.get(f"{BASE_URL}/metrics")
        print("Metrics:", r.json())
        
        # 4. Predict
        print("Testing /predict...")
        # Dummy features (needs to match scaler input size roughly, but RF handles mismatch sometimes or errors? 
        # Actually standard scaler expects same feature count. KDD99 has ~41 features.
        # My dummy create_dummy_data made 20 features. KDD99 'http' subset has fewer. 
        # So prediction might fail if feature count mismatch.
        # We'll just see the error or success.
        dummy_features = [0] * 41 
        r = requests.post(f"{BASE_URL}/predict", json={'features': dummy_features})
        print("Predict response:", r.json())

    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    # Wait for server to start if running immediately
    time.sleep(5)
    test_backend()
