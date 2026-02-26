"""
Simplified startup script for debugging
"""
import sys
print("=" * 60, flush=True)
print("SIMPLIFIED STARTUP - DEBUGGING MODE", flush=True)
print("=" * 60, flush=True)

# Test 1: Check if we can import
print("\n[1/4] Testing imports...", flush=True)
try:
    from feature_extractor import get_feature_extractor
    print("  ✓ Feature extractor import OK", flush=True)
except Exception as e:
    print(f"  ✗ Import failed: {e}", flush=True)
    sys.exit(1)

# Test 2: Try to create extractor
print("\n[2/4] Creating extractor instance...", flush=True)
try:
    extractor = get_feature_extractor()
    print("  ✓ Extractor instance created", flush=True)
except Exception as e:
    print(f"  ✗ Failed: {e}", flush=True)
    sys.exit(1)

# Test 3: Try to start capture
print("\n[3/4] Testing packet capture start (with timeout)...", flush=True)
try:
    extractor.start_capture(filter_str="tcp or udp")
    print("  ✓ Packet capture started successfully!", flush=True)
except PermissionError as e:
    print(f"  ⚠ Permission denied (expected on non-admin): {e}", flush=True)
    print("  → This is OK, will use sample fallback mode", flush=True)
except Exception as e:
    print(f"  ✗ Unexpected error: {e}", flush=True)
    import traceback
    traceback.print_exc()

# Test 4: Check services
print("\n[4/4] Checking service files...", flush=True)
import os
services = ["victim_app.py", "app.py", "proxy_service.py"]
for svc in services:
    if os.path.exists(svc):
        print(f"  ✓ {svc} found", flush=True)
    else:
        print(f"  ✗ {svc} MISSING!", flush=True)

print("\n" + "=" * 60, flush=True)
print("DEBUG TESTS COMPLETE", flush=True)
print("=" * 60, flush=True)
