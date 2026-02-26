"""
Feature Extractor Unit Tests
============================

Tests for CIC-IDS2017 feature extraction module.
"""

import pytest
import time
from scapy.all import IP, TCP, UDP, Ether
from feature_extractor import FlowKey, FlowStatistics, CICFeatureExtractor


class TestFlowKey:
    """Test flow key bidirectional matching."""
    
    def test_bidirectional_matching(self):
        """Test that forward and reverse flows map to same key."""
        key1 = FlowKey("192.168.1.1", "10.0.0.1", 12345, 80, 6)
        key2 = FlowKey("10.0.0.1", "192.168.1.1", 80, 12345, 6)
        
        assert key1 == key2
        assert hash(key1) == hash(key2)
    
    def test_different_flows(self):
        """Test different flows have different keys."""
        key1 = FlowKey("192.168.1.1", "10.0.0.1", 12345, 80, 6)
        key2 = FlowKey("192.168.1.1", "10.0.0.2", 12345, 80, 6)
        
        assert key1 != key2


class TestFlowStatistics:
    """Test flow statistics tracking."""
    
    def test_packet_counting(self):
        """Test forward/backward packet counting."""
        flow_key = FlowKey("192.168.1.1", "10.0.0.1", 12345, 80, 6)
        flow = FlowStatistics(flow_key, time.time())
        
        # Create mock packets
        packet_fwd = Ether()/IP(src="192.168.1.1", dst="10.0.0.1")/TCP(sport=12345, dport=80)
        packet_bwd = Ether()/IP(src="10.0.0.1", dst="192.168.1.1")/TCP(sport=80, dport=12345)
        
        flow.update_with_packet(packet_fwd, time.time(), is_forward=True)
        flow.update_with_packet(packet_bwd, time.time(), is_forward=False)
        
        assert flow.fwd_packets == 1
        assert flow.bwd_packets == 1
    
    def test_feature_extraction_length(self):
        """Test that exactly 78 features are extracted."""
        flow_key = FlowKey("192.168.1.1", "10.0.0.1", 12345, 80, 6)
        flow = FlowStatistics(flow_key, time.time())
        
        # Add some packets
        packet = Ether()/IP(src="192.168.1.1", dst="10.0.0.1")/TCP(sport=12345, dport=80)
        flow.update_with_packet(packet, time.time(), is_forward=True)
        
        features = flow.extract_features()
        assert len(features) == 78, f"Expected 78 features, got {len(features)}"
    
    def test_tcp_flags(self):
        """Test TCP flag counting."""
        flow_key = FlowKey("192.168.1.1", "10.0.0.1", 12345, 80, 6)
        flow = FlowStatistics(flow_key, time.time())
        
        # Create packet with SYN flag
        packet = Ether()/IP(src="192.168.1.1", dst="10.0.0.1")/TCP(sport=12345, dport=80, flags='S')
        flow.update_with_packet(packet, time.time(), is_forward=True)
        
        assert flow.syn_flag_count == 1
        assert flow.fin_flag_count == 0


class TestCICFeatureExtractor:
    """Test main feature extractor."""
    
    def test_initialization(self):
        """Test extractor initializes correctly."""
        extractor = CICFeatureExtractor()
        assert extractor.flows == {}
        assert not extractor.is_running
    
    def test_flow_creation(self):
        """Test that processing packet creates flow."""
        extractor = CICFeatureExtractor()
        
        # Create test packet
        packet = Ether()/IP(src="192.168.1.1", dst="10.0.0.1")/TCP(sport=12345, dport=80)
        extractor._process_packet(packet)
        
        assert extractor.get_flow_count() == 1
    
    def test_feature_extraction_for_flow(self):
        """Test extracting features for specific flow."""
        extractor = CICFeatureExtractor()
        
        # Process a packet
        packet = Ether()/IP(src="192.168.1.1", dst="10.0.0.1")/TCP(sport=12345, dport=80)
        extractor._process_packet(packet)
        
        # Extract features
        features = extractor.extract_features_for_flow("192.168.1.1", "10.0.0.1", 12345, 80, 6)
        
        assert features is not None
        assert len(features) == 78


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
