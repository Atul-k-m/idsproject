import requests
import time

BASE_URL = "http://localhost:5000"

def test_v6():
    print("Triggering V6 Training (SMOTE)... This may take time.")
    try:
        # 1. Trigger Train
        s = time.time()
        r = requests.post(f"{BASE_URL}/train")
        if r.status_code == 200:
            print(f"Training Complete in {time.time()-s:.2f}s")
            metrics = r.json().get('metrics', {})
            print("Hybrid Status:", metrics.get('Hybrid System', {}).get('status'))
            full_metrics = metrics
        else:
            print(f"Training Failed: {r.text}")
            return

        # 2. Check Samples (Real Presets)
        print("\nChecking Real Presets...")
        r = requests.get(f"{BASE_URL}/samples")
        samples = r.json().get('samples', {})
        print(f"Total Unique Attack Signatures: {len(samples)}")
        print("Labels found:", list(samples.keys())[:5], "...")
        
        if len(samples) > 2:
             print("PASS: Real presets extracted.")
        else:
             print("WARN: Few presets found. Check dataset path.")

        # 3. Check Custom/Simulation Robustness
        print("\nChecking Hybrid Logic Robustness...")
        # Get a benign sample
        benign_vec = None
        for k,v in samples.items(): 
             if 'BENIGN' in k.upper(): 
                  benign_vec = v
                  break
        
        if benign_vec:
             # Perturb it significantly to simulate a zero-day
             attack_vec = [x * 500 for x in benign_vec] 
             r = requests.post(f"{BASE_URL}/predict", json={'features': attack_vec})
             res = r.json().get('prediction', {})
             print(f"Zero-Day Test -> Risk: {res.get('risk_level')} (Score: {res.get('risk_score')})")
             print(f"RF Conf: {res.get('rf_confidence')}, ISO Score: {res.get('iso_score')}")
             
             if res.get('risk_level') in ['High', 'Critical']:
                  print("PASS: System detected anomaly despite unknown signature.")
             else:
                  print("FAIL: System missed the anomaly.")

    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    test_v6()
