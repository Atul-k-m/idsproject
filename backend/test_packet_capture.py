"""
Test Real-Time Packet Capture
==============================

This script tests if packet capture is working.
If it fails, you need to:
1. Install Npcap: https://npcap.com/
2. Enable "WinPcap API-compatible mode" during install
3. Run backend with administrator privileges
"""

print("Testing Packet Capture Setup...")
print("="*60)

try:
    print("\n[1/3] Importing feature extractor...")
    from feature_extractor import get_feature_extractor
    print("✓ Feature extractor imported successfully")
    
    print("\n[2/3] Getting extractor instance...")
    extractor = get_feature_extractor()
    print("✓ Extractor initialized")
    
    print("\n[3/3] Attempting to start packet capture...")
    extractor.start_capture(filter_str="tcp or udp")
    print("✓ Packet capture started!")
    
    print("\n" + "="*60)
    print("SUCCESS! Real-time mode is working")
    print("="*60)
    print(f"Mode: Real-Time Capture")
    print(f"Filter: tcp or udp")
    print(f"Flow timeout: {extractor.flow_timeout}s")
    print("\nStopping capture...")
    extractor.stop_capture()
    
except ImportError as e:
    print(f"\n✗ Import Error: {e}")
    print("\nFIX: Feature extractor module not found")
    
except PermissionError as e:
    print(f"\n✗ Permission Error: {e}")
    print("\nFIX:")
    print("  • Windows: Run terminal as Administrator")
    print("  • Linux/Mac: Run with sudo")
    print("  • Ensure Npcap is installed")
    
except OSError as e:
    print(f"\n✗ OS Error: {e}")
    print("\nFIX:")
    print("  • Install Npcap: https://npcap.com/")
    print("  • Enable 'WinPcap API-compatible mode' during install")
    print("  • Restart your computer after installing")
    
except Exception as e:
    print(f"\n✗ Unexpected Error: {e}")
    print(f"   Type: {type(e).__name__}")
    print("\nDEBUG INFO:")
    import traceback
    traceback.print_exc()

print("\n" + "="*60)
print("If capture failed, the system will use 'Sample Fallback' mode")
print("This works fine but uses pre-extracted features instead of live packets")
print("="*60)
