"""One manual HTTP probe: bounded DNS + pinned public IP + no redirects."""
import asyncio
import ipaddress
import socket
import ssl
import time
from dataclasses import asdict, dataclass
from urllib.parse import urlsplit

import aiohttp
import certifi
import dns.asyncresolver
import dns.exception
import dns.resolver

from .schemas import normalize_url, require_public_ip

TOTAL_TIMEOUT = 8.0
DNS_TIMEOUT = 2.0


@dataclass
class ProbeResult:
    available: bool = False
    resolved_ips: list[str] | None = None
    ip_address: str | None = None
    http_status: int | None = None
    response_time_ms: float = 0
    error: str | None = None

    def to_dict(self):
        return asdict(self)


class UnsafeTarget(ValueError):
    pass


async def resolve_public(host: str) -> list[str]:
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        resolver = dns.asyncresolver.Resolver()

        async def query(kind):
            try:
                answer = await resolver.resolve(host + '.', kind, lifetime=DNS_TIMEOUT, search=False)
                return [record.address for record in answer]
            except dns.resolver.NoAnswer:
                return []

        # Both address families must resolve successfully or have no answer.
        # A timeout in one family cannot hide an unsafe answer in that family.
        records = await asyncio.wait_for(asyncio.gather(query('A'), query('AAAA')), DNS_TIMEOUT + 0.1)
        addresses = sorted(set(records[0] + records[1]))
    else:
        addresses = [str(literal)]
    if not addresses:
        raise dns.resolver.NoAnswer
    try:
        return [require_public_ip(address) for address in addresses]
    except ValueError as exc:
        raise UnsafeTarget('non-public target blocked') from exc


class PinnedResolver(aiohttp.abc.AbstractResolver):
    def __init__(self, hostname: str, address: str):
        self.hostname = hostname
        self.address = require_public_ip(address)

    async def resolve(self, host, port=0, family=socket.AF_INET):
        if host != self.hostname:
            raise UnsafeTarget('unexpected hostname blocked')
        return [{'hostname': host, 'host': self.address, 'port': port,
                 'family': socket.AF_INET6 if ':' in self.address else socket.AF_INET,
                 'proto': socket.IPPROTO_TCP, 'flags': socket.AI_NUMERICHOST}]

    async def close(self):
        pass


async def fetch_status(url: str, host: str, address: str) -> int:
    # DNS is never repeated by the HTTP client. The original URL retains Host/SNI
    # and normal TLS certificate verification while the socket uses the pinned IP.
    tls = ssl.create_default_context(cafile=certifi.where())
    connector = aiohttp.TCPConnector(resolver=PinnedResolver(host, address), use_dns_cache=False, limit=1, ssl=tls)
    timeout = aiohttp.ClientTimeout(total=5, connect=3, sock_connect=3, sock_read=3)
    async with aiohttp.ClientSession(connector=connector, timeout=timeout, trust_env=False,
                                     cookie_jar=aiohttp.DummyCookieJar(), auto_decompress=False) as client:
        async with client.get(url, allow_redirects=False, headers={'User-Agent': 'SitePulse-Phase1/1.0'}) as response:
            # Do not download a body or follow a Location, even for a public URL.
            return response.status


async def probe(url: str) -> ProbeResult:
    result = ProbeResult(resolved_ips=[])
    started = time.monotonic()

    async def run():
        normalized = normalize_url(url)
        host = urlsplit(normalized).hostname.rstrip('.')
        result.resolved_ips = await resolve_public(host)
        result.ip_address = result.resolved_ips[0]
        result.http_status = await fetch_status(normalized, urlsplit(normalized).hostname, result.ip_address)
        result.available = 200 <= result.http_status < 400

    try:
        await asyncio.wait_for(run(), TOTAL_TIMEOUT)
    except (UnsafeTarget, ValueError):
        result.error = 'unsafe_target'
    except (asyncio.TimeoutError, dns.exception.Timeout):
        result.error = 'timeout'
    except dns.exception.DNSException:
        result.error = 'dns_error'
    except (aiohttp.ClientError, OSError):
        result.error = 'connection_error'
    finally:
        result.response_time_ms = round((time.monotonic() - started) * 1000, 2)
    return result
