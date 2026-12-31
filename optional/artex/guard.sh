#!/bin/sh
set -eu
# Own network namespace only. ARTEX itself does not have NET_ADMIN.
iptables -P OUTPUT DROP
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -d "$CACHE_IP" -p tcp --dport 8890 -j ACCEPT
iptables -A OUTPUT -d "$MODEL_IP" -p tcp --dport 8891 -j ACCEPT
iptables -A OUTPUT -d "$DB_IP" -p tcp --dport 5432 -m owner --uid-owner 0 -j ACCEPT
iptables -A OUTPUT -d 127.0.0.1/32 -m owner --uid-owner 0 -j ACCEPT
# IPv6 fails closed as well; no fallback to another route.
ip6tables -P OUTPUT DROP
ip6tables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
touch /tmp/guard-ready
if [ "${GUARD_INIT_ONLY:-0}" = 1 ]; then exit 0; fi
exec sleep infinity
