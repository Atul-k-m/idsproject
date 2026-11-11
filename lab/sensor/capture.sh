#!/bin/sh
# capture.sh start <file.pcap> | stop
# Full-run capture used for evaluation (whole flows, no segment boundaries).
set -eu
IFACE=$(cat /run/sensor_iface)
case "${1:-}" in
  start)
    mkdir -p "$(dirname "$2")"
    nohup tcpdump -i "$IFACE" -n -s 0 -U -Z root -w "$2" "not host ${LAB_IP:-172.28.0.5}" \
      < /dev/null > /tmp/fullcapture.log 2>&1 &
    echo $! > /run/fullcapture.pid
    sleep 1; echo "capturing on $IFACE -> $2" ;;
  stop)
    kill -INT "$(cat /run/fullcapture.pid)" 2>/dev/null || true
    sleep 2; cat /tmp/fullcapture.log ;;
  *) echo "usage: capture.sh start <file> | stop" >&2; exit 2 ;;
esac
