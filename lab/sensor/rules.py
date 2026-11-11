"""
Packet rules for the two lab attacks that flow features cannot see.

CICFlowMeter only builds TCP/UDP flows, so ARP spoofing never becomes a flow,
and a DNS tunnel shows up as ordinary 1-request/1-reply UDP flows (the data
is in the query names, which no flow feature looks at). These rules inspect
packets directly. Thresholds were fixed before any lab run and are not tuned
on lab results.

ARP spoofing — an ARP packet (request or reply) is flagged when
  A1  it claims an IP whose established IP->MAC binding has a different MAC, or
  A2  its sender MAC has already claimed a different IP (one MAC, two IPs).
  Bindings are learned from the first ARP seen for an IP and refreshed only by
  ARP that agrees with them, so a poisoner cannot overwrite them.

DNS tunnelling — a DNS query is flagged when
  D1  any label is >= 30 characters with Shannon entropy >= 3.5 bits/char, or
  D2  its base domain (last two labels) has had >= 20 distinct subdomains
      queried in the previous 60 seconds.

Works with scapy 2.4 (sensor image) and 2.6 (host).
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field

ARP_BINDING_TTL = 600.0          # seconds a learned binding stays authoritative
DNS_LABEL_MIN_LEN = 30
DNS_LABEL_MIN_ENTROPY = 3.5
DNS_WINDOW_SECONDS = 60.0
DNS_WINDOW_DISTINCT = 20


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


@dataclass
class ArpSpoofDetector:
    bindings: dict = field(default_factory=dict)     # ip -> (mac, last_seen)
    mac_ips: dict = field(default_factory=lambda: defaultdict(dict))  # mac -> {ip: last_seen}

    def check(self, ts: float, psrc: str, hwsrc: str) -> tuple[bool, str]:
        hwsrc = hwsrc.lower()
        if psrc in ("0.0.0.0", "") or hwsrc in ("00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff"):
            return False, ""
        reasons = []
        bound = self.bindings.get(psrc)
        if bound and bound[0] != hwsrc and ts - bound[1] <= ARP_BINDING_TTL:
            reasons.append(f"A1 {psrc} is bound to {bound[0]}, packet says {hwsrc}")
        others = [ip for ip, seen in self.mac_ips[hwsrc].items()
                  if ip != psrc and ts - seen <= ARP_BINDING_TTL]
        if others:
            reasons.append(f"A2 {hwsrc} already claimed {', '.join(sorted(others))}")
        if not reasons:
            # Only agreeing (or first-seen) ARP updates state, so a poisoner
            # cannot overwrite a binding by repeating itself.
            self.bindings[psrc] = (hwsrc, ts)
            self.mac_ips[hwsrc][psrc] = ts
        return bool(reasons), "; ".join(reasons)


@dataclass
class DnsTunnelDetector:
    recent: dict = field(default_factory=lambda: defaultdict(deque))  # base -> deque[(ts, sub)]

    def check(self, ts: float, qname: str) -> tuple[bool, str]:
        name = qname.lower().rstrip(".")
        labels = [p for p in name.split(".") if p]
        if len(labels) < 2:
            return False, ""
        base = ".".join(labels[-2:])
        sub = ".".join(labels[:-2])
        reasons = []
        for lab in labels[:-2]:
            if len(lab) >= DNS_LABEL_MIN_LEN:
                h = shannon_entropy(lab)
                if h >= DNS_LABEL_MIN_ENTROPY:
                    reasons.append(f"D1 label of {len(lab)} chars, entropy {h:.2f}")
                    break
        q = self.recent[base]
        while q and ts - q[0][0] > DNS_WINDOW_SECONDS:
            q.popleft()
        distinct = {s for _, s in q}
        if sub:
            q.append((ts, sub))
            distinct.add(sub)
        if len(distinct) >= DNS_WINDOW_DISTINCT:
            reasons.append(f"D2 {len(distinct)} distinct subdomains of {base} in {int(DNS_WINDOW_SECONDS)}s")
        return bool(reasons), "; ".join(reasons)


class PacketRules:
    """Stateful wrapper: feed packets in time order, get one record per ARP packet / DNS query."""

    def __init__(self) -> None:
        self.arp = ArpSpoofDetector()
        self.dns = DnsTunnelDetector()

    def process(self, pkt) -> dict | None:
        from scapy.layers.dns import DNS, DNSQR
        from scapy.layers.inet import IP, UDP
        from scapy.layers.l2 import ARP, Ether

        ts = float(pkt.time)
        if ARP in pkt:
            a = pkt[ARP]
            flagged, why = self.arp.check(ts, a.psrc, a.hwsrc)
            return {
                "kind": "arp", "ts": ts, "op": "reply" if a.op == 2 else "request",
                "psrc": a.psrc, "hwsrc": a.hwsrc.lower(), "pdst": a.pdst,
                "eth_src": pkt[Ether].src.lower() if Ether in pkt else "",
                "flagged": flagged, "reason": why,
            }
        if UDP in pkt and IP in pkt and pkt[UDP].dport == 53 and DNS in pkt:
            d = pkt[DNS]
            qd = d.qd
            if isinstance(qd, list):          # scapy >= 2.5: list of DNSQR
                qd = qd[0] if qd else None
            if d.qr != 0 or qd is None or not isinstance(qd, DNSQR):
                return None
            qname = qd.qname.decode("ascii", "replace") if isinstance(qd.qname, bytes) else str(qd.qname)
            flagged, why = self.dns.check(ts, qname)
            return {
                "kind": "dns", "ts": ts, "src": pkt[IP].src, "dst": pkt[IP].dst,
                "qname": qname.rstrip("."), "flagged": flagged, "reason": why,
            }
        return None


def _interesting(frame: bytes) -> bool:
    """Cheap byte-level pre-filter: Ethernet ARP, or IPv4/UDP to port 53."""
    if len(frame) < 14:
        return False
    ethertype = int.from_bytes(frame[12:14], "big")
    if ethertype == 0x0806:
        return True
    if ethertype != 0x0800 or len(frame) < 34 or frame[23] != 17:
        return False
    ihl = (frame[14] & 0x0F) * 4
    off = 14 + ihl
    return len(frame) >= off + 4 and int.from_bytes(frame[off + 2:off + 4], "big") == 53


def process_pcap(path: str, rules: PacketRules | None = None) -> list[dict]:
    """Run the rules over a pcap file; returns one record per ARP packet and DNS query."""
    from scapy.layers.l2 import Ether
    from scapy.utils import RawPcapReader

    rules = rules or PacketRules()
    out = []
    with RawPcapReader(path) as reader:
        for frame, meta in reader:
            if not _interesting(frame):
                continue
            pkt = Ether(frame)
            if hasattr(meta, "sec"):
                pkt.time = meta.sec + meta.usec / 1e6
            else:  # pcapng
                pkt.time = ((meta.tshigh << 32) + meta.tslow) / float(meta.tsresol)
            rec = rules.process(pkt)
            if rec is not None:
                out.append(rec)
    return out


if __name__ == "__main__":
    # python3 rules.py <capture.pcap> <out.jsonl>   (run inside the sensor container)
    import json
    import sys

    records = process_pcap(sys.argv[1])
    with open(sys.argv[2], "w") as fh:
        for rec in records:
            fh.write(json.dumps(rec) + "\n")
    print(f"{len(records)} ARP/DNS records, {sum(r['flagged'] for r in records)} flagged -> {sys.argv[2]}")
