import asyncio
import ssl
from unittest.mock import AsyncMock

import aiohttp
import dns.resolver
import pytest
from pydantic import ValidationError

from backend.app import monitoring
from backend.app.schemas import WebsiteCreate, require_public_ip


@pytest.mark.parametrize('url', [
    'http://127.0.0.1', 'http://10.0.0.1', 'http://169.254.169.254/latest',
    'http://192.168.1.1', 'http://172.16.0.1', 'http://0.0.0.0', 'http://224.0.0.1',
    'http://[::1]', 'http://[fc00::1]', 'http://[fe80::1]', 'http://[::ffff:127.0.0.1]',
    'http://localhost', 'http://thing.local', 'file:///etc/passwd', 'http://example.com:9000',
    'http://user:pass@example.com', 'http://example.com/#fragment', 'http://example.com\\@127.0.0.1',
    'http://2130706433', 'http://127.1', 'http://0177.0.0.1', 'http://[fe80::1%25en0]',
    'http://exa\nmple.com', 'https://example.com:80',
])
def test_unsafe_urls_rejected(url):
    with pytest.raises((ValidationError, ValueError)):
        WebsiteCreate(name='A', url=url)


@pytest.mark.parametrize('address', ['::ffff:8.8.8.8', '2002:0808:0808::1', '64:ff9b::808:808', 'fec0::1', '192.0.2.1', '255.255.255.255'])
def test_transition_and_reserved_ips_rejected(address):
    with pytest.raises(ValueError):
        require_public_ip(address)


def test_pinned_resolver_does_not_resolve_again():
    resolver = monitoring.PinnedResolver('example.com', '93.184.216.34')
    result = asyncio.run(resolver.resolve('example.com', 443))
    assert result[0]['host'] == '93.184.216.34'
    with pytest.raises(monitoring.UnsafeTarget):
        asyncio.run(resolver.resolve('other.example.com', 443))
    with pytest.raises(ValueError):
        monitoring.PinnedResolver('example.com', '127.0.0.1')


def test_mixed_public_private_dns_fails_closed(monkeypatch):
    class Record:
        def __init__(self, address): self.address = address

    resolver = AsyncMock()
    resolver.resolve.side_effect = [[Record('93.184.216.34')], [Record('::1')]]
    monkeypatch.setattr(monitoring.dns.asyncresolver, 'Resolver', lambda: resolver)
    with pytest.raises(monitoring.UnsafeTarget):
        asyncio.run(monitoring.resolve_public('example.com'))


@pytest.mark.parametrize('status,available', [(200, True), (301, True), (404, False), (500, False)])
def test_status_and_elapsed_time(monkeypatch, status, available):
    monkeypatch.setattr(monitoring, 'resolve_public', AsyncMock(return_value=['93.184.216.34']))
    fetch = AsyncMock(return_value=status)
    monkeypatch.setattr(monitoring, 'fetch_status', fetch)
    result = asyncio.run(monitoring.probe('https://example.com'))
    assert result.available is available
    assert result.http_status == status
    assert result.response_time_ms >= 0
    assert result.resolved_ips == ['93.184.216.34']
    assert result.ip_address == '93.184.216.34'
    fetch.assert_awaited_once_with('https://example.com/', 'example.com', '93.184.216.34')


@pytest.mark.parametrize('exception,error', [(dns.resolver.NXDOMAIN(), 'dns_error'),
    (asyncio.TimeoutError(), 'timeout'), (monitoring.UnsafeTarget(), 'unsafe_target'),
    (aiohttp.ClientConnectionError(), 'connection_error')])
def test_failed_probe_has_sanitized_result(monkeypatch, exception, error):
    monkeypatch.setattr(monitoring, 'resolve_public', AsyncMock(side_effect=exception))
    fetch = AsyncMock()
    monkeypatch.setattr(monitoring, 'fetch_status', fetch)
    result = asyncio.run(monitoring.probe('https://example.com'))
    assert result.error == error
    assert result.available is False
    assert result.http_status is None
    fetch.assert_not_awaited()


def test_total_deadline_is_enforced(monkeypatch):
    async def slow(host):
        await asyncio.sleep(0.1)
        return ['93.184.216.34']

    monkeypatch.setattr(monitoring, 'TOTAL_TIMEOUT', 0.01)
    monkeypatch.setattr(monitoring, 'resolve_public', slow)
    assert asyncio.run(monitoring.probe('https://example.com')).error == 'timeout'


def test_http_transport_no_redirects_proxies_body_or_insecure_tls(monkeypatch):
    calls = {}

    class Response:
        status = 302
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass

    class Client:
        def __init__(self, **kwargs): calls['session'] = kwargs
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        def get(self, url, **kwargs):
            calls['request'] = kwargs
            return Response()

    monkeypatch.setattr(monitoring.aiohttp, 'TCPConnector', lambda **kwargs: calls.setdefault('connector', kwargs))
    monkeypatch.setattr(monitoring.aiohttp, 'ClientSession', Client)
    assert asyncio.run(monitoring.fetch_status('https://example.com', 'example.com', '93.184.216.34')) == 302
    assert calls['session']['trust_env'] is False
    assert calls['session']['auto_decompress'] is False
    assert calls['request']['allow_redirects'] is False
    assert calls['connector']['ssl'].verify_mode == ssl.CERT_REQUIRED
    assert calls['connector']['ssl'].check_hostname is True
    assert isinstance(calls['connector']['resolver'], monitoring.PinnedResolver)
    assert calls['session']['timeout'].total == 5
