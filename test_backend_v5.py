import requests
import time
import sys

BASE_URL = "http://localhost:5000"

def test_v5():
    print("Testing V5 Features...")
    try:
        # 1. Check Base Vector
        print("[Check] /config/base-vector...")
        r = requests.get(f"{BASE_URL}/config/base-vector")
        vec = r.json().get('vector', [])
        print(f"Vector Length: {len(vec)}")
        # Check if it has non-zeros
        non_zeros = [x for x in vec if x != 0]
        print(f"Non-Zero Elements: {len(non_zeros)}")
        if len(non_zeros) > 5:
            print("PASS: Base vector appears populated.")
        else:
            print("WARN: Base vector is mostly zeros.")

        # 2. Check Simulation
        print("[Check] /simulate (DoS Attack)...")
        # Creating a fake high-volume feature set (just using base vector * 10)
        attack_vec = [x * 100 for x in vec]
        r = requests.post(f"{BASE_URL}/simulate", json={'features': attack_vec})
        sim = r.json().get('simulation', {})
        print(f"Action: {sim.get('action')}")
        print(f"Message: {sim.get('message')}")
        
    except Exception as e:
        print(f"Test failed: {e}")

if __name__ == "__main__":
    time.sleep(1)
    test_v5()
