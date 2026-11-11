# Sentinel network lab

Real packets, captured on the wire, turned into CIC-IDS2017 flow features by
CICFlowMeter and scored by the Sentinel models.

```
            lab bridge br-sentinel (172.28.0.0/24, internal, hub mode)
   ┌──────────────┬───────────────┬───────────────┬──────────────────┐
   │              │               │               │                  │
 victim .10    client .20     attacker .66     sensor .5 ──mgmt──► Sentinel backend
 sshd, vsftpd,  benign HTTP,   nmap, hping3,    tcpdump ->           :5001 /api/sensor/*
 apache2,       DNS, FTP, SSH  slowhttptest,    CICFlowMeter (Java)  -> 78 features -> RF + IF
 dnsmasq                       hydra, arpspoof, + ARP / DNS rules
                               DNS-tunnel server
```

| Scenario | Tool | What goes on the wire |
|---|---|---|
| Port scan | `nmap -sS / -sT / -sF / -sX / -sV` | SYN, connect, FIN and XMAS probes, then a service probe of 21/22/80 |
| SYN flood | `hping3 -S -i u500 -c 40000` | 40,000 SYNs to :80 at ~2,000/s |
| Slowloris | `slowhttptest -H -c 400` | 400 HTTP connections kept half-open with a header line every 10 s |
| SSH brute force | `hydra -t 4 ssh://victim` | password guesses from a 227-word list (none is correct) |
| FTP brute force | `hydra -t 8 ftp://victim` | same list against vsftpd |
| DNS tunnelling | `victim/dns_tunnel_client.py` -> `attacker/dns_tunnel_server.py` | a file exfiltrated as base32 labels in TXT queries, with command polling |
| ARP spoofing | `arpspoof -t victim -r client` | forged ARP replies poisoning both caches |

Benign traffic (web pages, DNS lookups, FTP downloads, SSH sessions with the
right password) runs from the client the whole time, except during the ARP
attack.

## Run it

Needs Docker (Docker Desktop on Windows/macOS) and the flow models
(`python eval/train_flow_model.py`, which needs the CIC-IDS2017 CSVs).

```powershell
cd backend; python start_all.py        # optional: live view on the dashboard (Network Lab tab)
python lab/run_lab.py                  # build, run every scenario, evaluate (~11 min)
python lab/run_lab.py --quick          # shorter smoke run (~5 min)
```

Each run writes `lab/runs/<run_id>/`: `capture.pcap` (whole run),
`capture.pcap_Flow.csv` (CICFlowMeter), `rules.jsonl`, `schedule.json`,
`metrics.json`, `scored_flows.csv.gz`. The metrics are also copied to
`eval/results/lab_<run_id>.json`.

Manual use:

```powershell
docker compose -f lab/docker-compose.yml up -d --build
docker compose -f lab/docker-compose.yml exec client rm /tmp/benign.pause     # start benign traffic
docker compose -f lab/docker-compose.yml exec attacker /lab/attacks/portscan.sh
docker compose -f lab/docker-compose.yml logs -f sensor
```

## How the capture works

A Linux bridge only forwards unicast frames to the port that owns the
destination MAC, so a container on the bridge normally sees only its own
traffic. The one-shot `hubmode` service sets the bridge's MAC ageing time to
0; the bridge then forgets every address immediately and floods every frame to
every port, like a hub or a SPAN port. `run_lab.py` checks this before it
starts, by pinging client -> victim and counting what the sensor captured.

The live sensor cuts the capture into 15-second segments, so long connections
(slowloris) are split into several flows on the dashboard. The evaluation uses
a separate whole-run capture converted in one pass, so flows are not cut.

## Ground truth

Labels come from the topology, not from the detector: flows that involve the
attacker belong to the attack that was running (the attacker sends nothing
else), flows between client and victim are benign. ARP packets carrying the
attacker's MAC for someone else's IP are the spoofed ones; DNS queries from
the victim to the attacker are tunnel traffic.
