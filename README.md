# Wake a sleeping machine with defut

`wake.py` turns on powered-down computers remotely by sending Wake-on-LAN "magic packets" over UDP.

## Before it can work

The sending side is easy. The machine being woken has to cooperate:

- [ ] Wake-on-LAN is enabled in its BIOS or UEFI settings.
- [ ] Its operating system leaves the network card armed at shutdown or sleep.
- [ ] It is on wired Ethernet with standby power. Wake over Wi-Fi is often unavailable.
- [ ] You know the MAC address of that wired card.

## Finding the MAC address

Ask the target machine while it is still on: `ip link` on Linux, `ifconfig` on macOS, `getmac /v` or `ipconfig /all` on Windows. Choose the entry for the wired adapter, not Wi-Fi or a virtual interface. A router's list of connected devices usually shows it too.

## Send

```
python3 wake.py 00:00:5e:00:53:01
```

MAC addresses may be written with colons, hyphens, Cisco-style dots or nothing between the bytes.

For machines you wake often, list them in `hosts.json` (see the included one). A value is either a MAC string or an object with `mac`, `broadcast` and `port`. Then use the name, and preview with `-n`, which sends nothing:

```
$ python3 wake.py nas -n
```

```text
would send 3 x 102 bytes to 192.0.2.255:9 for nas (00:00:5e:00:53:01)
```

The entry said `192.0.2.0/24`; a subnet is converted to its broadcast address. `--list` prints the names you have.

Several targets can go on one line. All are validated first, so one typo means nothing is sent.

## Nothing happened?

`sent` only means your operating system accepted the packet. Wake-on-LAN has no reply.

1. **Wrong broadcast address.** The default `255.255.255.255` leaves through one interface only. With a VPN or two networks, give the target subnet: `-b 192.168.1.0/24`.
2. **Different network.** Routers usually do not forward broadcasts. Run the script from a machine on the same LAN, for instance over SSH.
3. **Port.** 9 is the default; some setups expect 7. Try `-p 7`.
4. **SecureOn.** If the card requires a password, pass `--password 01:02:03:04:05:06`. Only the six-byte form is supported, and it travels unencrypted.
5. **Still nothing.** Watch UDP port 9 on another machine in that LAN with a packet capture tool to see whether the packet arrives.

## Options

| Flag | Effect |
|---|---|
| `--hosts FILE` | host list, default `hosts.json` in the current folder |
| `-b`, `--broadcast` | address or subnet, overrides the host entry |
| `-p`, `--port` | UDP port, overrides the host entry |
| `-c`, `--count` | packets per target, default 3 |
| `-n`, `--dry-run` | show what would be sent |

Bad input or a network error exits 1. A missing hosts file is not an error when you give MAC addresses directly. Packets to one target are spaced a tenth of a second apart.

## Out of scope

IPv4 only. There is no status check afterwards, no discovery of MAC addresses and no shutdown command. Anyone on your LAN can send the same packet, so do not treat wake-up as a protected action.
