import json
import socket
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from backend.app.config import get_settings
from backend.app.main import create_app
from backend.app.whoami import router
from backend.sockets.server import handle_connection, open_listener


@pytest.mark.parametrize('client_ip,expected', [('127.0.0.1', 'local'), ('::1', 'local'),
                                                ('192.0.2.5', 'local'), ('192.0.2.6', 'remote')])
def test_whoami_uses_socket_peer(monkeypatch, client_ip, expected):
    monkeypatch.setenv('SERVER_IP', '192.0.2.5')
    get_settings.cache_clear()
    try:
        with TestClient(create_app(partner_routers=(router,)), client=(client_ip, 42000)) as client:
            response = client.get('/api/v1/whoami', headers={'X-Forwarded-For': '192.0.2.99'})
        assert response.json() == {
            'success': True, 'error': None,
            'data': {'client_ip': client_ip, 'server_ip': '192.0.2.5', 'classification': expected},
        }
    finally:
        get_settings.cache_clear()


@pytest.mark.parametrize('bind', ['127.0.0.1', '0.0.0.0'])
def test_tcp_listener_reports_actual_endpoints(bind):
    def serve_one(listener):
        accepted, _ = listener.accept()
        with accepted:
            handle_connection(accepted)

    with open_listener(bind, 0) as listener, ThreadPoolExecutor(max_workers=1) as worker:
        listener.settimeout(3)
        result = worker.submit(serve_one, listener)
        with socket.create_connection(('127.0.0.1', listener.getsockname()[1]), timeout=2) as peer:
            peer.sendall(b'hello\n')
            with peer.makefile('r', encoding='ascii') as stream:
                reply = json.loads(stream.readline())
            assert (reply['client_ip'], reply['client_port']) == peer.getsockname()
            assert (reply['server_ip'], reply['server_port']) == peer.getpeername()
            assert reply['classification'] == 'LOCAL'
        result.result(timeout=3)
