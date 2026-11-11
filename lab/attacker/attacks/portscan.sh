#!/bin/sh
# Port scans of the victim with nmap: TCP SYN, TCP connect, FIN and XMAS
# sweeps, then a light service/version probe of the open ports.
set -u
T=${VICTIM:?VICTIM not set}
nmap -n -Pn -sS -T4 -p 1-5000 "$T"
nmap -n -Pn -sT -T4 --top-ports 1000 "$T"
nmap -n -Pn -sF -T4 --top-ports 200 "$T"
nmap -n -Pn -sX -T4 --top-ports 200 "$T"
nmap -n -Pn -sV --version-light -p 21,22,80 "$T"
