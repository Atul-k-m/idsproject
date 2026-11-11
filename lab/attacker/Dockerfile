FROM debian:12.7-slim

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      nmap hping3 slowhttptest hydra dsniff python3 dnsutils iproute2 iputils-ping curl procps \
 && rm -rf /var/lib/apt/lists/*

COPY attacks/ /lab/attacks/
COPY passwords.txt /lab/passwords.txt
COPY dns_tunnel_server.py /lab/dns_tunnel_server.py
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh /lab/attacks/*.sh

ENTRYPOINT ["/entrypoint.sh"]
