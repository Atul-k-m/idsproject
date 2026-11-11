#!/bin/bash
# Benign traffic from the client to the victim: web browsing, DNS lookups,
# FTP downloads and interactive-style SSH sessions, with random think time.
# Pauses while /tmp/benign.pause exists.
V=${VICTIM:-172.28.0.10}
PASS='Lab-Admin-2026!'
SSH_OPTS="-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5"
pages=(/ /index.html /news.html /docs.html /big.txt /missing.html)
names=(www.lab files.lab intranet.lab mail.lab client.lab)

while true; do
  if [ -f /tmp/benign.pause ]; then sleep 1; continue; fi
  r=$((RANDOM % 100))
  if [ $r -lt 40 ]; then
    # browse 1-4 pages over one keep-alive connection
    n=$((RANDOM % 4 + 1)); urls=()
    for _ in $(seq $n); do urls+=("http://$V${pages[$((RANDOM % ${#pages[@]}))]}"); done
    curl -s --max-time 10 "${urls[@]}" > /dev/null
  elif [ $r -lt 70 ]; then
    dig +short +time=2 +tries=1 @"$V" "${names[$((RANDOM % ${#names[@]}))]}" A > /dev/null
  elif [ $r -lt 85 ]; then
    f=$([ $((RANDOM % 2)) -eq 0 ] && echo notes.txt || echo report.bin)
    curl -s -o /dev/null --max-time 20 "ftp://admin:$PASS@$V/$f"
  else
    sshpass -p "$PASS" ssh $SSH_OPTS admin@"$V" 'uptime; ls -la; wc -l notes.txt; sleep 1' > /dev/null 2>&1
  fi
  sleep "$(awk -v s=$RANDOM 'BEGIN{srand(s); printf "%.2f", 0.3 + rand() * 1.7}')"
done
