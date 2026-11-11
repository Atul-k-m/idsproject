#!/bin/sh
# Put the lab bridge in hub mode: with MAC ageing time 0 the Linux bridge
# forgets every learned address at once and floods all frames to all ports,
# so the sensor's NIC sees attacker<->victim traffic (a software SPAN port).
# Runs once, in the Docker host's network namespace, with CAP_NET_ADMIN.
set -eu
BR=${1:-br-sentinel}
for i in $(seq 1 30); do
  [ -d "/sys/class/net/$BR" ] && break
  sleep 1
done
[ -d "/sys/class/net/$BR" ] || { echo "hubmode: bridge $BR not found" >&2; exit 1; }
ip link set dev "$BR" type bridge ageing_time 0
echo "hubmode: $BR ageing_time=$(cat /sys/class/net/$BR/bridge/ageing_time)"
