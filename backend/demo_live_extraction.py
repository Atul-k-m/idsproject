"""
Live Feature Extraction Demo
============================

Demonstrates real-time feature extraction from captured traffic.
"""

import time
from feature_extractor import get_feature_extractor

print("\n" + "="*60)
print("LIVE FEATURE EXTRACTION DEMO")
print("="*60 + "\n")

# Get extractor instance
extractor = get_feature_extractor()

print("[INFO] Feature extractor initialized")
print(f"[INFO] Current flow count: {extractor.get_flow_count()}")
print("\n[DEMO] Not starting packet capture (requires admin/sudo)")
print("[DEMO] In production, call: extractor.start_capture()\n")

# Demo: Create mock flow and extract features
from scapy.all import Ether, IP, TCP
import numpy as np

print("[DEMO] Creating mock HTTP flow...")

# Simulate 5 packets in a flow
packets = [
    Ether()/IP(src="192.168.1.100", dst="93.184.216.34")/TCP(sport=54321, dport=80, flags='S'),  # SYN
    Ether()/IP(src="93.184.216.34", dst="192.168.1.100")/TCP(sport=80, dport=54321, flags='SA'),  # SYN-ACK
    Ether()/IP(src="192.168.1.100", dst="93.184.216.34")/TCP(sport=54321, dport=80, flags='A'),  # ACK
    Ether()/IP(src="192.168.1.100", dst="93.184.216.34")/TCP(sport=54321, dport=80, flags='PA')/"GET / HTTP/1.1",  # DATA
    Ether()/IP(src="93.184.216.34", dst="192.168.1.100")/TCP(sport=80, dport=54321, flags='PA')/"HTTP/1.1 200 OK",  # RESPONSE
]

# Process packets
timestamp = time.time()
for i, pkt in enumerate(packets):
    extractor._process_packet(pkt)
    time.sleep(0.01)  # Small delay

print(f"[DEMO] Processed {len(packets)} packets")
print(f"[DEMO] Active flows: {extractor.get_flow_count()}")

# Extract features
features = extractor.extract_features_for_flow("192.168.1.100", "93.184.216.34", 54321, 80, 6)

if features:
    print(f"\n[SUCCESS] Extracted {len(features)} features!")
    print("\nSample Features:")
    print(f"  Feature[0] (Duration): {features[0]:.2f}")
    print(f"  Feature[1] (Fwd Packets): {features[1]}")
    print(f"  Feature[2] (Bwd Packets): {features[2]}")
    print(f"  Feature[24] (FIN Count): {features[24]}")
    print(f"  Feature[25] (SYN Count): {features[25]}")
    print(f"  Feature[26] (RST Count): {features[26]}")
    
    # Verify all features are numeric
    features_array = np.array(features)
    print(f"\n[VALIDATION]")
    print(f"  Feature count: {len(features)} {'✓' if len(features) == 78 else '✗'}")
    print(f"  All numeric: {'✓' if np.all(np.isfinite(features_array)) else '✗'}")
    print(f"  Min value: {np.min(features_array):.4f}")
    print(f"  Max value: {np.max(features_array):.4f}")

else:
    print("[ERROR] Failed to extract features")

print("\n" + "="*60)
print("DEMO COMPLETE") 
print("="*60 + "\n")
