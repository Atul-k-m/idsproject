FROM debian:12.7-slim

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      openssh-server vsftpd apache2 dnsmasq python3 iproute2 procps \
 && rm -rf /var/lib/apt/lists/*

# Lab account. The password is deliberately NOT in the attacker's wordlist,
# so the brute-force runs fail every attempt (like most real brute forcing).
RUN useradd -m -s /bin/bash admin \
 && echo 'admin:Lab-Admin-2026!' | chpasswd \
 && mkdir -p /run/sshd /var/run/vsftpd/empty \
 && ssh-keygen -A \
 && printf 'PasswordAuthentication yes\nMaxStartups 100:30:200\nMaxAuthTries 6\nUseDNS no\n' > /etc/ssh/sshd_config.d/lab.conf \
 && head -c 2000000 /dev/urandom > /home/admin/report.bin \
 && seq 1 20000 > /home/admin/notes.txt \
 && chown admin:admin /home/admin/*

COPY vsftpd.conf /etc/vsftpd.conf
COPY dnsmasq.conf /etc/dnsmasq.conf
COPY www/ /var/www/html/
COPY dns_tunnel_client.py /opt/implant/dns_tunnel_client.py
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh && head -c 300000 /dev/urandom | base64 > /var/www/html/big.txt

EXPOSE 21 22 53/udp 80
ENTRYPOINT ["/entrypoint.sh"]
