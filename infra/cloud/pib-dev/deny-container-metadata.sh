#!/bin/sh
# Phase 2: deny every Docker bridge a metadata path, including the backend.
# Install before dockerd can restore containers; host SSM retains its own access.
set -eu
for interface in docker+ br+; do
    for family in iptables ip6tables; do
        case "$family" in
            iptables) endpoint=169.254.169.254/32 ;;
            ip6tables) endpoint=fd00:ec2::254/128 ;;
        esac
        if ! "$family" -w -t raw -C PREROUTING -i "$interface" -d "$endpoint" -j DROP 2>/dev/null; then
            "$family" -w -t raw -I PREROUTING 1 -i "$interface" -d "$endpoint" -j DROP
        fi
    done
done
