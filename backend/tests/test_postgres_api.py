from unittest.mock import AsyncMock

import pytest
from sqlalchemy import func, select

from backend.app import websites
from backend.app.models import MonitoringResult, Website
from backend.app.monitoring import ProbeResult
from backend.app.ports import Principal

pytestmark = pytest.mark.postgres


def create(client, **changes):
    return client.post('/api/v1/websites', json={'name': 'Example', 'url': 'https://example.com', **changes})


def test_crud_encryption_and_duplicate_rollback(api):
    client, db, principal, cipher = api
    response = create(client, contact_phone='+923001234567')
    assert response.status_code == 201
    data = response.json()['data']
    website_id = data['id']
    assert data['contact_phone'] == '+923001234567'
    stored = db.get(Website, website_id)
    assert stored.contact_phone_encrypted != data['contact_phone']
    assert cipher.decrypt(stored.contact_phone_encrypted) == data['contact_phone']
    assert 'encrypted' not in str(data.keys())
    assert create(client).status_code == 400
    assert len(client.get('/api/v1/websites').json()['data']) == 1
    assert client.get(f'/api/v1/websites/{website_id}').status_code == 200
    response = client.patch(f'/api/v1/websites/{website_id}', json={'name': 'Changed', 'contact_phone': None})
    assert response.status_code == 200
    assert response.json()['data']['name'] == 'Changed'
    assert response.json()['data']['contact_phone'] is None
    assert client.delete(f'/api/v1/websites/{website_id}').status_code == 200
    assert client.get(f'/api/v1/websites/{website_id}').status_code == 404


def test_all_object_routes_enforce_ownership_even_admin(api, monkeypatch):
    client, db, principal, cipher = api
    website_id = create(client).json()['data']['id']
    fetch = AsyncMock()
    monkeypatch.setattr(websites, 'probe', fetch)
    for other in [Principal(2, 'user'), Principal(3, 'admin')]:
        principal['value'] = other
        assert client.get('/api/v1/websites').json()['data'] == []
        for method, path, body in [
            ('GET', '', None), ('PATCH', '', {'name': 'Stolen'}), ('DELETE', '', None),
            ('POST', '/check', None), ('GET', '/history', None),
        ]:
            response = client.request(method, f'/api/v1/websites/{website_id}{path}', json=body)
            assert response.status_code == 403
    fetch.assert_not_awaited()


def test_monitoring_history_snapshot_order_and_cascade(api, monkeypatch):
    client, db, principal, cipher = api
    website_id = create(client).json()['data']['id']
    monkeypatch.setattr(websites, 'probe', AsyncMock(return_value=ProbeResult(True, ['93.184.216.34'], '93.184.216.34', 200, 12.3)))
    first = client.post(f'/api/v1/websites/{website_id}/check')
    assert first.status_code == 201
    assert first.json()['data']['http_status'] == 200
    assert client.patch(f'/api/v1/websites/{website_id}', json={'url': 'https://example.org'}).status_code == 200
    monkeypatch.setattr(websites, 'probe', AsyncMock(return_value=ProbeResult(resolved_ips=[], error='dns_error')))
    second = client.post(f'/api/v1/websites/{website_id}/check')
    assert second.status_code == 201
    history = client.get(f'/api/v1/websites/{website_id}/history').json()['data']
    assert len(history) == 2
    assert history[0]['error'] == 'dns_error'
    assert history[0]['checked_url'] == 'https://example.org/'
    assert history[1]['checked_url'] == 'https://example.com/'
    assert len(client.get(f'/api/v1/websites/{website_id}/history?limit=1&offset=1').json()['data']) == 1
    assert client.delete(f'/api/v1/websites/{website_id}').status_code == 200
    assert db.scalar(select(func.count()).select_from(MonitoringResult)) == 0
