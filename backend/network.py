from ipaddress import IPv6Address, ip_address
from typing import Literal


def normalized_address(value: str):
    address = ip_address(value)
    if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
        return address.ipv4_mapped
    return address


def classify_peer(peer_ip: str, server_ip: str) -> Literal['local', 'remote']:
    peer = normalized_address(peer_ip)
    return 'local' if peer.is_loopback or peer == normalized_address(server_ip) else 'remote'
