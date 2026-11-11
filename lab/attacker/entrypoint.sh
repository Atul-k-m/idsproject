#!/bin/sh
# The DNS-tunnel server listens all the time; the attacks are started by run_lab.py
# (or by hand: docker compose exec attacker /lab/attacks/portscan.sh).
python3 -u /lab/dns_tunnel_server.py --domain t.exfil.lab > /tmp/dns_tunnel_server.log 2>&1 &
echo "attacker ready (DNS-tunnel server on udp/53)"
exec tail -f /dev/null
