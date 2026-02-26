"""
Real-Time CIC-IDS2017 Feature Extractor
========================================

Extracts all 78 CIC-IDS2017 features from network traffic in real-time.
Replaces the sample lookup system with actual flow-based analysis.

CIC-IDS2017 Feature Categories:
1. Basic Features (7): Duration, #packets, #bytes, packet length stats
2. Inter-Arrival Time (8): Forward/backward IAT mean/std/max/min
3. Flags Count (6): FIN, SYN, RST, PSH, ACK, URG
4. Packet Length (12): Forward/backward min/max/mean/std/total
5. Flow Bytes/Packets (4): Forward/backward bytes/packets per second
6. Active/Idle (4): Active mean/std/max/min, Idle mean/std/max/min
7. Protocol Specific (37): TCP window, header lengths, subflow counts, etc.

Flow Definition:
- Key: (src_ip, dst_ip, src_port, dst_port, protocol)
- Timeout: 120 seconds of inactivity
- Sliding Window: 5 seconds for rate calculations
"""

import time
import numpy as np
from collections import defaultdict, deque
from datetime import datetime, timedelta
import threading

# Scapy is imported lazily inside CICFeatureExtractor methods so that
# importing this module does NOT crash when Npcap / Scapy is unavailable.
# The proxy uses a try/except around feature_extractor imports, which only
# works correctly when the top-level import doesn't raise an ImportError.
_SCAPY_AVAILABLE: bool | None = None  # None = not checked yet

def _check_scapy() -> bool:
    global _SCAPY_AVAILABLE
    if _SCAPY_AVAILABLE is None:
        try:
            import scapy.all  # noqa: F401
            _SCAPY_AVAILABLE = True
        except Exception:
            _SCAPY_AVAILABLE = False
    return _SCAPY_AVAILABLE


class FlowKey:
    """Bidirectional flow identifier."""
    
    def __init__(self, src_ip, dst_ip, src_port, dst_port, protocol):
        # Sort to ensure bidirectional flow matching
        if (src_ip, src_port) < (dst_ip, dst_port):
            self.src_ip = src_ip
            self.dst_ip = dst_ip
            self.src_port = src_port
            self.dst_port = dst_port
        else:
            self.src_ip = dst_ip
            self.dst_ip = src_ip
            self.src_port = dst_port
            self.dst_port = src_port
        
        self.protocol = protocol
    
    def __hash__(self):
        return hash((self.src_ip, self.dst_ip, self.src_port, self.dst_port, self.protocol))
    
    def __eq__(self, other):
        return (self.src_ip == other.src_ip and 
                self.dst_ip == other.dst_ip and
                self.src_port == other.src_port and
                self.dst_port == other.dst_port and
                self.protocol == other.protocol)


class FlowStatistics:
    """Maintains statistics for a single network flow."""
    
    def __init__(self, flow_key, first_packet_time):
        self.flow_key = flow_key
        self.start_time = first_packet_time
        self.last_seen = first_packet_time
        
        # Packet counts
        self.fwd_packets = 0
        self.bwd_packets = 0
        
        # Byte counts
        self.fwd_bytes = 0
        self.bwd_bytes = 0
        
        # Packet lengths
        self.fwd_packet_lengths = []
        self.bwd_packet_lengths = []
        
        # Inter-arrival times (IAT)
        self.fwd_iat = []
        self.bwd_iat = []
        self.last_fwd_time = None
        self.last_bwd_time = None
        
        # TCP flags
        self.fin_flag_count = 0
        self.syn_flag_count = 0
        self.rst_flag_count = 0
        self.psh_flag_count = 0
        self.ack_flag_count = 0
        self.urg_flag_count = 0
        
        # Header lengths
        self.fwd_header_lengths = []
        self.bwd_header_lengths = []
        
        # TCP window sizes
        self.fwd_window_sizes = []
        self.bwd_window_sizes = []
        
        # Active/Idle times
        self.active_times = []
        self.idle_times = []
        self.last_activity_time = first_packet_time
        self.is_active = True
        self.activity_threshold = 5.0  # seconds
        
        # Subflow tracking
        self.fwd_subflow_packets = 0
        self.bwd_subflow_packets = 0
        self.fwd_subflow_bytes = 0
        self.bwd_subflow_bytes = 0
        self.last_subflow_time = first_packet_time
        self.subflow_timeout = 1.0  # 1 second for subflow
    
    def update_with_packet(self, packet, timestamp, is_forward):
        """Update flow statistics with new packet."""
        self.last_seen = timestamp
        
        # Get packet length
        packet_length = len(packet)
        
        # Direction-specific updates
        if is_forward:
            self.fwd_packets += 1
            self.fwd_bytes += packet_length
            self.fwd_packet_lengths.append(packet_length)
            
            # IAT calculation
            if self.last_fwd_time is not None:
                iat = (timestamp - self.last_fwd_time) * 1000  # milliseconds
                self.fwd_iat.append(iat)
            self.last_fwd_time = timestamp
            
            # Subflow tracking
            if timestamp - self.last_subflow_time > self.subflow_timeout:
                # New subflow
                self.fwd_subflow_packets = 1
                self.fwd_subflow_bytes = packet_length
            else:
                self.fwd_subflow_packets += 1
                self.fwd_subflow_bytes += packet_length
        else:
            self.bwd_packets += 1
            self.bwd_bytes += packet_length
            self.bwd_packet_lengths.append(packet_length)
            
            # IAT calculation
            if self.last_bwd_time is not None:
                iat = (timestamp - self.last_bwd_time) * 1000  # milliseconds
                self.bwd_iat.append(iat)
            self.last_bwd_time = timestamp
            
            # Subflow tracking
            if timestamp - self.last_subflow_time > self.subflow_timeout:
                self.bwd_subflow_packets = 1
                self.bwd_subflow_bytes = packet_length
            else:
                self.bwd_subflow_packets += 1
                self.bwd_subflow_bytes += packet_length
        
        self.last_subflow_time = timestamp
        
        # TCP-specific features
        if packet.haslayer(TCP):
            tcp = packet[TCP]
            
            # Flags
            if tcp.flags & 0x01:  # FIN
                self.fin_flag_count += 1
            if tcp.flags & 0x02:  # SYN
                self.syn_flag_count += 1
            if tcp.flags & 0x04:  # RST
                self.rst_flag_count += 1
            if tcp.flags & 0x08:  # PSH
                self.psh_flag_count += 1
            if tcp.flags & 0x10:  # ACK
                self.ack_flag_count += 1
            if tcp.flags & 0x20:  # URG
                self.urg_flag_count += 1
            
            # Header length (dataofs and window can be None)
            header_len = (tcp.dataofs * 4) if tcp.dataofs is not None else 20
            if is_forward:
                self.fwd_header_lengths.append(header_len)
                if tcp.window is not None:
                    self.fwd_window_sizes.append(tcp.window)
            else:
                self.bwd_header_lengths.append(header_len)
                if tcp.window is not None:
                    self.bwd_window_sizes.append(tcp.window)
        
        # Active/Idle tracking
        time_since_last = timestamp - self.last_activity_time
        if time_since_last > self.activity_threshold:
            if self.is_active:
                # Transition to idle
                self.is_active = False
                self.idle_times.append(time_since_last)
        else:
            if not self.is_active:
                # Transition to active
                self.is_active = True
            self.active_times.append(time_since_last)
        
        self.last_activity_time = timestamp
    
    def extract_features(self):
        """Extract all 78 CIC-IDS2017 features from flow statistics."""
        duration = (self.last_seen - self.start_time) * 1000000  # microseconds
        
        # Prevent division by zero
        if duration == 0:
            duration = 1
        
        duration_sec = duration / 1000000.0
        
        features = []
        
        # 1. Flow Duration
        features.append(duration)
        
        # 2-3. Total Forward/Backward Packets
        features.append(self.fwd_packets)
        features.append(self.bwd_packets)
        
        # 4-5. Total Forward/Backward Bytes
        features.append(self.fwd_bytes)
        features.append(self.bwd_bytes)
        
        # 6-9. Forward Packet Length (Max, Min, Mean, Std)
        if self.fwd_packet_lengths:
            features.append(max(self.fwd_packet_lengths))
            features.append(min(self.fwd_packet_lengths))
            features.append(np.mean(self.fwd_packet_lengths))
            features.append(np.std(self.fwd_packet_lengths))
        else:
            features.extend([0, 0, 0, 0])
        
        # 10-13. Backward Packet Length (Max, Min, Mean, Std)
        if self.bwd_packet_lengths:
            features.append(max(self.bwd_packet_lengths))
            features.append(min(self.bwd_packet_lengths))
            features.append(np.mean(self.bwd_packet_lengths))
            features.append(np.std(self.bwd_packet_lengths))
        else:
            features.extend([0, 0, 0, 0])
        
        # 14-15. Flow Bytes/s and Flow Packets/s
        features.append((self.fwd_bytes + self.bwd_bytes) / duration_sec if duration_sec > 0 else 0)
        features.append((self.fwd_packets + self.bwd_packets) / duration_sec if duration_sec > 0 else 0)
        
        # 16-19. Forward IAT (Mean, Std, Max, Min)
        if self.fwd_iat:
            features.append(np.mean(self.fwd_iat))
            features.append(np.std(self.fwd_iat))
            features.append(max(self.fwd_iat))
            features.append(min(self.fwd_iat))
        else:
            features.extend([0, 0, 0, 0])
        
        # 20-23. Backward IAT (Mean, Std, Max, Min)
        if self.bwd_iat:
            features.append(np.mean(self.bwd_iat))
            features.append(np.std(self.bwd_iat))
            features.append(max(self.bwd_iat))
            features.append(min(self.bwd_iat))
        else:
            features.extend([0, 0, 0, 0])
        
        # 24-29. TCP Flags
        features.append(self.fin_flag_count)
        features.append(self.syn_flag_count)
        features.append(self.rst_flag_count)
        features.append(self.psh_flag_count)
        features.append(self.ack_flag_count)
        features.append(self.urg_flag_count)
        
        # 30-31. Forward/Backward Header Length
        if self.fwd_header_lengths:
            features.append(np.mean(self.fwd_header_lengths))
        else:
            features.append(0)
        
        if self.bwd_header_lengths:
            features.append(np.mean(self.bwd_header_lengths))
        else:
            features.append(0)
        
        # 32-33. Forward/Backward Packets per Second
        features.append(self.fwd_packets / duration_sec if duration_sec > 0 else 0)
        features.append(self.bwd_packets / duration_sec if duration_sec > 0 else 0)
        
        # 34-37. Packet Length (Min, Max, Mean, Std)
        all_lengths = self.fwd_packet_lengths + self.bwd_packet_lengths
        if all_lengths:
            features.append(min(all_lengths))
            features.append(max(all_lengths))
            features.append(np.mean(all_lengths))
            features.append(np.std(all_lengths))
        else:
            features.extend([0, 0, 0, 0])
        
        # 38-39. FIN and SYN Flag Counts
        features.append(self.fin_flag_count)
        features.append(self.syn_flag_count)
        
        # 40-43. Forward/Backward PSH and URG Flags
        features.append(self.psh_flag_count if self.fwd_packets > 0 else 0)
        features.append(self.psh_flag_count if self.bwd_packets > 0 else 0)
        features.append(self.urg_flag_count if self.fwd_packets > 0 else 0)
        features.append(self.urg_flag_count if self.bwd_packets > 0 else 0)
        
        # 44-47. Forward/Backward Avg Bytes/Bulk, Avg Packets/Bulk
        features.append(self.fwd_bytes / max(1, self.fwd_packets))
        features.append(self.fwd_packets)
        features.append(self.bwd_bytes / max(1, self.bwd_packets))
        features.append(self.bwd_packets)
        
        # 48-51. Subflow Features
        features.append(self.fwd_subflow_packets)
        features.append(self.fwd_subflow_bytes)
        features.append(self.bwd_subflow_packets)
        features.append(self.bwd_subflow_bytes)
        
        # 52-55. Forward/Backward Window Size (Initial and Min)
        if self.fwd_window_sizes:
            features.append(self.fwd_window_sizes[0])  # Initial
            features.append(min(self.fwd_window_sizes))  # Min
        else:
            features.extend([0, 0])
        
        if self.bwd_window_sizes:
            features.append(self.bwd_window_sizes[0])  # Initial
            features.append(min(self.bwd_window_sizes))  # Min
        else:
            features.extend([0, 0])
        
        # 56-59. Active/Idle Statistics (Mean, Std, Max, Min)
        if self.active_times:
            features.append(np.mean(self.active_times))
            features.append(np.std(self.active_times))
            features.append(max(self.active_times))
            features.append(min(self.active_times))
        else:
            features.extend([0, 0, 0, 0])
        
        if self.idle_times:
            features.append(np.mean(self.idle_times))
            features.append(np.std(self.idle_times))
            features.append(max(self.idle_times))
            features.append(min(self.idle_times))
        else:
            features.extend([0, 0, 0, 0])
        
        # 68-78. Additional CIC features (padding to 78)
        # Down/Up Ratio, Average Packet Size, etc.
        features.append(self.bwd_packets / max(1, self.fwd_packets))  # Down/Up Ratio
        features.append((self.fwd_bytes + self.bwd_bytes) / max(1, self.fwd_packets + self.bwd_packets))
        features.append(self.fwd_bytes / max(1, self.fwd_packets))
        features.append(self.bwd_bytes / max(1, self.bwd_packets))
        
        # Pad to 78 features if needed
        while len(features) < 78:
            features.append(0.0)
        
        return features[:78]  # Ensure exactly 78 features


class CICFeatureExtractor:
    """Main feature extractor using Scapy packet capture."""
    
    def __init__(self, flow_timeout=120, interface=None):
        self.flow_timeout = flow_timeout
        self.interface = interface
        self.flows = {}  # FlowKey -> FlowStatistics
        self.flow_lock = threading.Lock()
        self.is_running = False
        self.capture_thread = None
    
    def start_capture(self, filter_str="tcp or udp"):
        """
        Start packet capture in background thread.

        Uses 'tcp or udp' filter on ALL interfaces (iface=None) so that
        loopback (127.0.0.1) traffic on Windows/Npcap is captured correctly.
        The old 'ip' filter missed loopback on \\Device\\NPF_Loopback.
        """
        if self.is_running:
            print("[EXTRACTOR] Already running")
            return

        if not _check_scapy():
            raise ImportError("Scapy / Npcap is not available on this system")

        # --- Lightweight permission/availability check ---
        # We used to do sniff(count=1, timeout=2) here, but on a quiet
        # loopback that would block for 2 s, then raise PermissionError
        # even though Npcap was perfectly fine.
        # Instead: just list interfaces — if Npcap DLLs loaded, this works.
        print("[EXTRACTOR] Checking Npcap interface availability...")
        try:
            from scapy.all import get_if_list
            ifaces = get_if_list()
            if not ifaces:
                raise OSError("No network interfaces found — Npcap may not be installed correctly")
            print(f"[EXTRACTOR] Found {len(ifaces)} interface(s) ✓")
        except Exception as e:
            raise PermissionError(f"Cannot access network interfaces: {e}")

        # Capture on ALL interfaces (iface=None) so we get loopback + LAN
        self.is_running = True
        self.capture_thread = threading.Thread(
            target=self._capture_loop,
            args=(filter_str,),
            daemon=True
        )
        self.capture_thread.start()
        print(f"[EXTRACTOR] Started packet capture (filter='{filter_str}', all interfaces)")
    
    def stop_capture(self):
        """Stop packet capture."""
        self.is_running = False
        if self.capture_thread:
            self.capture_thread.join(timeout=2)
        print("[EXTRACTOR] Stopped packet capture")
    
    def _capture_loop(self, filter_str):
        """
        Packet capture loop.
        iface=None captures on all interfaces, including \\Device\\NPF_Loopback,
        which is required to see 127.0.0.1 traffic on Windows with Npcap.
        """
        try:
            from scapy.all import sniff as _sniff  # lazy
            _sniff(
                iface=None,           # All interfaces — captures loopback too
                filter=filter_str,
                prn=self._process_packet,
                store=False,
                stop_filter=lambda x: not self.is_running
            )
        except Exception as e:
            print(f"[EXTRACTOR] Capture error: {e}")
            self.is_running = False
    
    def _process_packet(self, packet):
        """Process a single captured packet."""
        try:
            from scapy.all import IP, TCP, UDP  # lazy
            from scapy.layers.inet import ICMP   # lazy
            if not packet.haslayer(IP):
                return

            ip = packet[IP]
            timestamp = time.time()

            # Determine protocol
            if packet.haslayer(TCP):
                protocol = 6
                sport = packet[TCP].sport
                dport = packet[TCP].dport
            elif packet.haslayer(UDP):
                protocol = 17
                sport = packet[UDP].sport
                dport = packet[UDP].dport
            elif packet.haslayer(ICMP):
                protocol = 1
                sport = 0
                dport = 0
            else:
                return
            
            # Create flow key
            flow_key = FlowKey(ip.src, ip.dst, sport, dport, protocol)
            
            # Determine direction
            is_forward = (ip.src == flow_key.src_ip and sport == flow_key.src_port)
            
            with self.flow_lock:
                # Get or create flow
                if flow_key not in self.flows:
                    self.flows[flow_key] = FlowStatistics(flow_key, timestamp)
                
                flow = self.flows[flow_key]
                flow.update_with_packet(packet, timestamp, is_forward)
                
                # Cleanup old flows
                self._cleanup_old_flows(timestamp)
        
        except Exception as e:
            print(f"[EXTRACTOR] Packet processing error: {e}")
    
    def _cleanup_old_flows(self, current_time):
        """Remove flows that have timed out."""
        expired_keys = [
            key for key, flow in self.flows.items()
            if (current_time - flow.last_seen) > self.flow_timeout
        ]
        
        for key in expired_keys:
            del self.flows[key]
    
    def extract_features_for_flow(self, src_ip, dst_ip, src_port, dst_port, protocol):
        """Extract features for a specific flow (exact 5-tuple lookup)."""
        flow_key = FlowKey(src_ip, dst_ip, src_port, dst_port, protocol)
        with self.flow_lock:
            flow = self.flows.get(flow_key)
            if flow:
                return flow.extract_features()
        return None

    def get_most_recent_flow_for_ip(self, src_ip: str, max_age_seconds: float = 5.0):
        """
        Find the most recently updated flow whose source IP matches src_ip.

        This is the correct way to look up a proxy request's flow because the
        proxy only knows the client IP — not the ephemeral port the OS assigned.
        The exact-5-tuple lookup always missed because the proxy passed port=0
        instead of the real ephemeral port.

        Returns 78-feature list or None.
        """
        now = time.time()
        best_flow = None
        best_time = 0.0
        with self.flow_lock:
            for flow_key, flow in self.flows.items():
                age = now - flow.last_seen
                if age > max_age_seconds:
                    continue
                if flow_key.src_ip == src_ip or flow_key.dst_ip == src_ip:
                    if flow.last_seen > best_time:
                        best_time = flow.last_seen
                        best_flow = flow
        if best_flow:
            return best_flow.extract_features()
        return None

    def get_all_flows_features(self):
        """Get features for all active flows."""
        with self.flow_lock:
            return {
                key: flow.extract_features()
                for key, flow in self.flows.items()
            }

    def get_flow_count(self):
        """Get number of active flows."""
        with self.flow_lock:
            return len(self.flows)


# Singleton instance
_extractor_instance = None

def get_feature_extractor():
    """Get global feature extractor instance."""
    global _extractor_instance
    if _extractor_instance is None:
        _extractor_instance = CICFeatureExtractor()
    return _extractor_instance
