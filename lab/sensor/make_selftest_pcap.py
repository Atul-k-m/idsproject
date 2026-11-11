"""
Write selftest.pcap (standard library only): one HTTP/TCP connection with a
three-way handshake and FIN teardown, plus one DNS query/answer. The sensor
image runs CICFlowMeter on it at build time to prove jnetpcap loads and flows
come out.

    python lab/sensor/make_selftest_pcap.py lab/sensor/selftest.pcap
"""

from __future__ import annotations

import struct
import sys


def checksum(data: bytes) -> int:
    if len(data) % 2:
        data += b"\x00"
    s = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return ~s & 0xFFFF


def ip_bytes(addr: str) -> bytes:
    return bytes(int(x) for x in addr.split("."))


def mac_bytes(mac: str) -> bytes:
    return bytes(int(x, 16) for x in mac.split(":"))


def ipv4(src: str, dst: str, proto: int, payload: bytes, ident: int) -> bytes:
    hdr = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(payload), ident, 0x4000, 64, proto, 0,
                      ip_bytes(src), ip_bytes(dst))
    return hdr[:10] + struct.pack("!H", checksum(hdr)) + hdr[12:] + payload


def tcp(src, dst, sport, dport, seq, ack, flags, window, data=b""):
    off_flags = (5 << 12) | flags
    hdr = struct.pack("!HHIIHHHH", sport, dport, seq, ack, off_flags, window, 0, 0)
    pseudo = ip_bytes(src) + ip_bytes(dst) + struct.pack("!BBH", 0, 6, len(hdr) + len(data))
    csum = checksum(pseudo + hdr + data)
    return hdr[:16] + struct.pack("!H", csum) + hdr[18:] + data


def udp(src, dst, sport, dport, data):
    hdr = struct.pack("!HHHH", sport, dport, 8 + len(data), 0)
    pseudo = ip_bytes(src) + ip_bytes(dst) + struct.pack("!BBH", 0, 17, len(hdr) + len(data))
    return hdr[:6] + struct.pack("!H", checksum(pseudo + hdr + data) or 0xFFFF) + data


def dns_query(qid: int, name: str, answer_ip: str | None = None) -> bytes:
    qname = b"".join(bytes([len(p)]) + p.encode() for p in name.split(".")) + b"\x00"
    if answer_ip is None:
        return struct.pack("!HHHHHH", qid, 0x0100, 1, 0, 0, 0) + qname + struct.pack("!HH", 1, 1)
    return (struct.pack("!HHHHHH", qid, 0x8580, 1, 1, 0, 0) + qname + struct.pack("!HH", 1, 1)
            + b"\xc0\x0c" + struct.pack("!HHIH", 1, 1, 60, 4) + ip_bytes(answer_ip))


def main(path: str) -> None:
    C, V = "172.28.0.20", "172.28.0.10"
    CM, VM = "02:42:ac:1c:00:14", "02:42:ac:1c:00:0a"
    FIN, SYN, PSH, ACK = 0x01, 0x02, 0x08, 0x10
    req = b"GET / HTTP/1.1\r\nHost: 172.28.0.10\r\n\r\n"
    resp = b"HTTP/1.1 200 OK\r\nContent-Length: 20\r\n\r\n" + b"x" * 20
    t = 1_700_000_000.0
    frames = []

    def add(dt, smac, dmac, src, dst, l4, proto):
        nonlocal t
        t += dt
        ip = ipv4(src, dst, proto, l4, ident=len(frames) + 1)
        frames.append((t, mac_bytes(dmac) + mac_bytes(smac) + b"\x08\x00" + ip))

    up = (CM, VM, C, V)
    down = (VM, CM, V, C)
    add(0.0, *up, tcp(C, V, 40000, 80, 1000, 0, SYN, 64240), 6)
    add(0.0002, *down, tcp(V, C, 80, 40000, 5000, 1001, SYN | ACK, 65160), 6)
    add(0.0001, *up, tcp(C, V, 40000, 80, 1001, 5001, ACK, 502), 6)
    add(0.001, *up, tcp(C, V, 40000, 80, 1001, 5001, PSH | ACK, 502, req), 6)
    add(0.0005, *down, tcp(V, C, 80, 40000, 5001, 1001 + len(req), PSH | ACK, 509, resp), 6)
    add(0.01, *up, tcp(C, V, 40000, 80, 1001 + len(req), 5001 + len(resp), FIN | ACK, 502), 6)
    add(0.0003, *down, tcp(V, C, 80, 40000, 5001 + len(resp), 1002 + len(req), FIN | ACK, 509), 6)
    add(0.0001, *up, tcp(C, V, 40000, 80, 1002 + len(req), 5002 + len(resp), ACK, 502), 6)
    add(0.2, *up, udp(C, V, 50000, 53, dns_query(7, "www.lab")), 17)
    add(0.0004, *down, udp(V, C, 53, 50000, dns_query(7, "www.lab", V)), 17)

    with open(path, "wb") as fh:
        fh.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))   # pcap, Ethernet
        for ts, frame in frames:
            sec = int(ts)
            fh.write(struct.pack("<IIII", sec, int(round((ts - sec) * 1e6)), len(frame), len(frame)))
            fh.write(frame)
    print(f"wrote {len(frames)} packets to {path}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "selftest.pcap")
