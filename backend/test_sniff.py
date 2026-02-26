"""
Test if scapy sniff blocks
"""
import sys
import signal
import time

def timeout_handler(signum, frame):
    raise TimeoutError("Sniff timed out!")

print("Testing scapy sniff behavior...", flush=True)

try:
    from scapy.all import sniff
    print("Scapy imported successfully", flush=True)
    
    print("Attempting sniff with timeout=2, count=1...", flush=True)
    start = time.time()
    
    # This should return after 2 seconds or 1 packet
    result = sniff(count=1, timeout=2)
    
    elapsed = time.time() - start
    print(f"Sniff completed in {elapsed:.2f} seconds", flush=True)
    print(f"Captured {len(result)} packets", flush=True)
    
except PermissionError as e:
    print(f"Permission error (expected): {e}", flush=True)
except Exception as e:
    print(f"Error: {e}", flush=True)
    import traceback
    traceback.print_exc()

print("Test complete!", flush=True)
