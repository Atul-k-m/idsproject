import requests
import time
import sys

BASE_URL = "http://localhost:5000"

def test_backend_v2():
    print("Testing Backend V2 (Hybrid)...")
    try:
        # 1. Health
        print("[Check] /health")
        r = requests.get(f"{BASE_URL}/health")
        print(r.json())
        
        # 2. Train
        print("[Check] /train (RF + Isolation Forest)...")
        r = requests.post(f"{BASE_URL}/train")
        print(r.json())
        
        # 3. Predict Hybrid (Normal Sample)
        print("[Check] /predict (Normal Sample)...")
        # Dummy features (size 41 for KDD? actually our dummy data gen might make 20, KDD is 41/42)
        # Using the /samples endpoint to get valid sample size!
        samples = requests.get(f"{BASE_URL}/samples").json()['samples']
        normal_data = samples['Normal Traffic']
        
        r = requests.post(f"{BASE_URL}/predict", json={'features': normal_data})
        print("Normal Pred:", r.json())

        # 4. Predict Hybrid (Attack Sample)
        attack_data = samples['Port Scanning']
        r = requests.post(f"{BASE_URL}/predict", json={'features': attack_data})
        print("Attack Pred:", r.json())
        
        # 5. Check Website
        print("[Check] /check-website (google.com)...")
        r = requests.post(f"{BASE_URL}/check-website", json={'url': 'google.com'})
        print("Website Check:", r.json())

    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    time.sleep(2)
    test_backend_v2()
