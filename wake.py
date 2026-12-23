#!/usr/bin/env python3
"""defut: send Wake-on-LAN magic packets to powered-down computers."""
import argparse
import ipaddress
import json
import re
import socket
import sys
import time


def parse_mac(text):
    compact = text.strip()
    if not re.fullmatch(r"(?:[0-9a-fA-F]{2}([:-]))(?:[0-9a-fA-F]{2}\1){4}[0-9a-fA-F]{2}"
                        r"|[0-9a-fA-F]{12}|(?:[0-9a-fA-F]{4}\.){2}[0-9a-fA-F]{4}", compact):
        raise ValueError(f"not a MAC address: {text!r}")
    return bytes.fromhex(re.sub(r"[:.-]", "", compact))


def magic_packet(mac, password=None):
    """Six 0xFF bytes, the MAC sixteen times, then an optional SecureOn password."""
    packet = b"\xff" * 6 + mac * 16
    return packet + parse_mac(password) if password else packet


def load_hosts(path):
    try:
        with open(path, encoding="utf-8") as fh:
            hosts = json.load(fh)
    except FileNotFoundError:
        return {}
    if not isinstance(hosts, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return hosts


def resolve(target, hosts, args):
    entry = hosts.get(target, target)
    if isinstance(entry, str):
        entry = {"mac": entry}
    if "mac" not in entry:
        raise ValueError(f"host {target!r} has no mac")
    broadcast = args.broadcast or entry.get("broadcast", "255.255.255.255")
    if "/" in broadcast:
        broadcast = str(ipaddress.ip_network(broadcast, strict=False).broadcast_address)
    port = args.port if args.port is not None else int(entry.get("port", 9))
    if not 0 < port < 65536:
        raise ValueError(f"port out of range: {port}")
    return parse_mac(entry["mac"]), broadcast, port


def send(packet, address, port, count, gap=0.1):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for i in range(count):
            sock.sendto(packet, (address, port))
            if i + 1 < count:
                time.sleep(gap)


def main():
    ap = argparse.ArgumentParser(prog="wake.py", description="Wake computers remotely with magic packets.")
    ap.add_argument("targets", nargs="*", help="MAC addresses or names from the hosts file")
    ap.add_argument("--hosts", default="hosts.json")
    ap.add_argument("-b", "--broadcast", help="address, or a subnet such as 192.168.1.0/24")
    ap.add_argument("-p", "--port", type=int)
    ap.add_argument("-c", "--count", type=int, default=3)
    ap.add_argument("--password", help="SecureOn password, written like a MAC")
    ap.add_argument("-n", "--dry-run", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    try:
        hosts = load_hosts(args.hosts)
        if args.list:
            for name, entry in hosts.items():
                print(f"{name}: {entry['mac'] if isinstance(entry, dict) else entry}")
            return 0
        if not args.targets:
            ap.error("name at least one target")
        if args.count < 1:
            ap.error("--count must be at least 1")
        # validate every target before sending anything
        jobs = [(t, *resolve(t, hosts, args)) for t in args.targets]
        for name, mac, address, port in jobs:
            packet = magic_packet(mac, args.password)
            if not args.dry_run:
                send(packet, address, port, args.count)
            verb = "would send" if args.dry_run else "sent"
            print(f"{verb} {args.count} x {len(packet)} bytes to {address}:{port} for {name} ({mac.hex(':')})")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
