"""
Start Packet Capture for Real-Time Feature Extraction
=====================================================

Run this to enable real-time CIC-IDS2017 feature extraction.
Requires admin/sudo permissions on most systems.
"""

from feature_extractor import get_feature_extractor

print("="*60)
print("STARTING REAL-TIME PACKET CAPTURE")
print("="*60)
print()

extractor = get_feature_extractor()

print("[INFO] Initializing packet capture...")
print("[INFO] This requires admin/sudo permissions")
print()

try:
    extractor.start_capture(filter_str="tcp or udp")
    print("[SUCCESS] Packet capture started!")
    print(f"[INFO] Mode: Real-Time Capture")
    print(f"[INFO] Filter: tcp or udp")
    print(f"[INFO] Flow timeout: {extractor.flow_timeout}s")
    print()
    print("Press Ctrl+C to stop capture...")
    print("="*60)
    
    # Keep running
    import time
    while True:
        time.sleep(5)
        flow_count = extractor.get_flow_count()
        print(f"[STATUS] Active flows: {flow_count}")
        
except KeyboardInterrupt:
    print("\n[INFO] Stopping packet capture...")
    extractor.stop_capture()
    print("[INFO] Capture stopped")
except Exception as e:
    print(f"[ERROR] Failed to start capture: {e}")
    print()
    print("On Windows: Install Npcap from https://npcap.com/")
    print("On Linux: Run with sudo")
