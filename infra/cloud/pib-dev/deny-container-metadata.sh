#!/bin/sh
# Rootful bridge policy. Host-originated SSM traffic uses OUTPUT, not PREROUTING.
# Run before Docker. Changing mode requires separate workload-release approval.
set -eu
mode=${1:-deny}
case "$mode" in deny|workload) ;; *) echo 'Unknown metadata mode' >&2; exit 64 ;; esac
test "$(id -u)" = 0
umask 077
mkdir -m 0700 /run/pib-dev-metadata 2>/dev/null || test -d /run/pib-dev-metadata
test ! -L /run/pib-dev-metadata
test "$(stat -c '%u:%a' /run/pib-dev-metadata)" = 0:700
test ! -L /run/pib-dev-metadata/policy.lock
exec 9>/run/pib-dev-metadata/policy.lock
flock -n 9

# Fail-closed barriers: interrupted updates never open peer credential access.
iptables -w -t raw -I PREROUTING 1 -d 169.254.169.254/32 -m comment --comment pib-dev-metadata-transition -j DROP
ip6tables -w -t raw -I PREROUTING 1 -d fd00:ec2::254/128 -m comment --comment pib-dev-metadata-transition -j DROP
for family in iptables ip6tables; do
    case "$family" in
        iptables) endpoint=169.254.169.254/32; chain=PIB-DEV-IMDS4 ;;
        ip6tables) endpoint=fd00:ec2::254/128; chain=PIB-DEV-IMDS6 ;;
    esac
    "$family" -w -t raw -N "$chain" 2>/dev/null || "$family" -w -t raw -S "$chain" >/dev/null
    "$family" -w -t raw -F "$chain"
    if test "$family" = iptables && test "$mode" = workload; then
        "$family" -w -t raw -A "$chain" -i br-pib-dev-edge -s 172.30.156.3/32 -d "$endpoint" -p tcp --dport 80 -j ACCEPT
    fi
    "$family" -w -t raw -A "$chain" -j DROP
    while "$family" -w -t raw -C PREROUTING -d "$endpoint" -j "$chain" 2>/dev/null; do
        "$family" -w -t raw -D PREROUTING -d "$endpoint" -j "$chain"
    done
    # Keep the barrier first until both families have their complete policy.
    "$family" -w -t raw -I PREROUTING 2 -d "$endpoint" -j "$chain"
done
for family in iptables ip6tables; do
    case "$family" in iptables) endpoint=169.254.169.254/32 ;; ip6tables) endpoint=fd00:ec2::254/128 ;; esac
    while "$family" -w -t raw -C PREROUTING -d "$endpoint" -m comment --comment pib-dev-metadata-transition -j DROP 2>/dev/null; do
        "$family" -w -t raw -D PREROUTING -d "$endpoint" -m comment --comment pib-dev-metadata-transition -j DROP
    done
done
