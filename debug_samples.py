import requests
import json

try:
    print("Checking /samples endpoint...")
    r = requests.get('http://localhost:5000/samples')
    print(f"Status Code: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        print("Status:", data.get('status'))
        samples = data.get('samples')
        print(f"Samples Type: {type(samples)}")
        if samples:
            print(f"Sample Count: {len(samples)}")
            print("First Key:", list(samples.keys())[0])
        else:
            print("Samples are empty!")
    else:
        print("Endpoint failed.")
except Exception as e:
    print(f"Connection failed: {e}")
