#!/bin/sh
# Start the victim's services and keep the container alive.
set -e
/usr/sbin/sshd
/usr/sbin/vsftpd /etc/vsftpd.conf &
dnsmasq --conf-file=/etc/dnsmasq.conf
apache2ctl start
echo "victim: sshd, vsftpd, dnsmasq, apache2 started"
exec tail -f /dev/null
