"""ARP-spoof and DNS-tunnel rule logic (no scapy needed)."""

import base64
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from rules import ArpSpoofDetector, DnsTunnelDetector, shannon_entropy  # noqa: E402

VIC, CLI, ATK = "172.28.0.10", "172.28.0.20", "172.28.0.66"
VM, CM, AM = "02:42:ac:1c:00:0a", "02:42:ac:1c:00:14", "02:42:ac:1c:00:42"


def test_arp_consistent_traffic_is_clean():
    d = ArpSpoofDetector()
    for t in range(10):
        assert d.check(t, CLI, CM) == (False, "")
        assert d.check(t + 0.5, VIC, VM) == (False, "")


def test_arp_poisoning_is_flagged_and_cannot_overwrite_binding():
    d = ArpSpoofDetector()
    d.check(0, CLI, CM)
    d.check(1, VIC, VM)
    d.check(2, ATK, AM)                       # attacker resolves the victim first
    for t in range(3, 10):
        flagged, why = d.check(t, CLI, AM)    # claims the client's IP with the attacker MAC
        assert flagged and "A1" in why and "A2" in why
    assert d.bindings[CLI][0] == CM           # binding still points at the real client
    assert d.check(11, CLI, CM)[0] is False   # arpspoof's re-ARP with the true MAC is clean


def test_arp_one_mac_two_ips_flags_even_without_prior_binding():
    d = ArpSpoofDetector()
    d.check(0, ATK, AM)
    flagged, why = d.check(1, CLI, AM)
    assert flagged and "A2" in why


def test_arp_binding_expires():
    d = ArpSpoofDetector()
    d.check(0, CLI, CM)
    assert d.check(10_000, CLI, "02:42:ac:1c:00:99")[0] is False   # address legitimately reassigned


def b32(data: bytes) -> str:
    return base64.b32encode(data).decode().rstrip("=").lower()


def test_dns_benign_names_are_clean():
    d = DnsTunnelDetector()
    for t, name in enumerate(["www.lab", "files.lab", "intranet.lab", "mail.lab", "client.lab"] * 20):
        assert d.check(t * 0.5, name) == (False, "")


def test_dns_tunnel_labels_are_flagged():
    d = DnsTunnelDetector()
    flagged, why = d.check(0, f"0.{b32(os.urandom(35))}.a1b2c3.t.exfil.lab")
    assert flagged and "D1" in why


def test_dns_subdomain_burst_flags_short_names():
    d = DnsTunnelDetector()
    results = [d.check(t * 0.2, f"p{t}.a1b2c3.t.exfil.lab")[0] for t in range(30)]
    assert not any(results[:19]) and all(results[19:])


def test_entropy():
    assert shannon_entropy("aaaa") == 0
    assert round(shannon_entropy("ab"), 3) == 1.0
    assert shannon_entropy(b32(os.urandom(35))) > 4.0
