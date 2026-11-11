FROM debian:12.7-slim

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      curl openssh-client sshpass dnsutils iproute2 iputils-ping procps \
 && rm -rf /var/lib/apt/lists/*

COPY benign.sh /lab/benign.sh
RUN chmod +x /lab/benign.sh

# Starts paused; run_lab.py removes /tmp/benign.pause to begin generating traffic.
ENTRYPOINT ["/bin/sh", "-c", "touch /tmp/benign.pause && exec /lab/benign.sh"]
