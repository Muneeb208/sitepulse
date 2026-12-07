from unittest.mock import MagicMock

import pytest
from fastapi import APIRouter, HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app import main
from backend.app.config import get_settings
from backend.app.database import get_db, require_postgres16
from backend.app.ports import Principal
from backend.app.schemas import WebsiteCreate, WebsitePatch
from backend.app.websites import owned


def client_authenticated():
    app = main.create_app(current_user_dependency=lambda: Principal(1, 'user'))
    app.dependency_overrides[get_db] = lambda: MagicMock()
    return TestClient(app, raise_server_exceptions=False)


def test_protected_routes_fail_closed():
    app = main.create_app()
    with TestClient(app) as client:
        for method, path in [('get', '/api/v1/websites'), ('post', '/api/v1/websites/1/check'), ('get', '/api/v1/websites/1/history')]:
            response = getattr(client, method)(path)
            assert response.status_code == 401
            assert response.json() == {'success': False, 'data': None, 'error': 'not logged in'}


@pytest.mark.parametrize('payload', [
    {}, {'name': '', 'url': 'https://example.com'}, {'name': 'Example', 'url': 'ftp://example.com'},
    {'name': 'Example', 'url': 'https://example.com', 'owner_id': 2},
    {'name': 'Example', 'url': 'https://example.com', 'contact_phone': 'abc'},
])
def test_validation_400(payload):
    with client_authenticated() as client:
        response = client.post('/api/v1/websites', json=payload)
        assert response.status_code == 400
        assert response.json()['success'] is False
        assert response.json()['data'] is None


def test_malformed_json_path_and_query_validation():
    with client_authenticated() as client:
        assert client.post('/api/v1/websites', content='{', headers={'content-type': 'application/json'}).status_code == 400
        assert client.get('/api/v1/websites/abc').status_code == 400
        assert client.get('/api/v1/websites?limit=101').status_code == 400
        assert client.get('/api/v1/websites?offset=-1').status_code == 400


@pytest.mark.parametrize('payload', [{}, {'name': None}, {'url': None}, {'name': '   '}])
def test_patch_rejects_empty_or_null_required_fields(payload):
    with pytest.raises(ValidationError):
        WebsitePatch.model_validate(payload)


def test_patch_can_clear_phone():
    assert WebsitePatch(contact_phone=None).model_dump(exclude_unset=True) == {'contact_phone': None}


def test_phone_fails_without_encryption_integration():
    with client_authenticated() as client:
        response = client.post('/api/v1/websites', json={'name': 'A', 'url': 'https://example.com', 'contact_phone': '+923001234567'})
        assert response.status_code == 500
        assert response.json()['data'] is None


@pytest.mark.parametrize('reachable', [True, False])
def test_health_env_and_boolean(monkeypatch, reachable):
    monkeypatch.setenv('SERVER_HOSTNAME', 'test-host')
    monkeypatch.setenv('SERVER_IP', '192.168.50.25')
    get_settings.cache_clear()
    monkeypatch.setattr(main, 'database_reachable', lambda: reachable)
    try:
        with TestClient(main.create_app()) as client:
            response = client.get('/api/v1/health')
            assert response.status_code == 200
            assert response.json() == {'success': True, 'data': {'hostname': 'test-host', 'ip': '192.168.50.25', 'database': reachable}, 'error': None}
    finally:
        get_settings.cache_clear()


def test_generic_error_is_sanitized():
    app = main.create_app(current_user_dependency=lambda: Principal(1, 'user'))

    def broken_database():
        raise RuntimeError('private database password')

    app.dependency_overrides[get_db] = broken_database
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get('/api/v1/websites')
        assert response.status_code == 500
        assert response.json() == {'success': False, 'data': None, 'error': 'server error'}
        assert client.get('/not-found').status_code == 404
        assert client.put('/api/v1/health').json()['success'] is False


def test_openapi_no_422_or_broken_schema_references():
    schema = main.create_app().openapi()
    names = schema['components']['schemas']

    def visit(value):
        if isinstance(value, dict):
            if '$ref' in value:
                assert value['$ref'].split('/')[-1] in names
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(schema)
    for path in schema['paths'].values():
        for operation in path.values():
            assert '422' not in operation.get('responses', {})


@pytest.mark.parametrize('version,valid', [(160000, True), (160012, True), (170010, False), (150000, False)])
def test_database_major_version_guard(version, valid):
    connection = MagicMock()
    connection.scalar.return_value = version
    if valid:
        require_postgres16(connection)
    else:
        with pytest.raises(RuntimeError):
            require_postgres16(connection)


def test_config_refuses_other_drivers_and_remote_db(monkeypatch):
    for url in ['sqlite://', 'postgresql+psycopg://a@127.0.0.1/db', 'postgresql+psycopg2://a@192.168.1.2/db', 'postgresql+psycopg2://a@127.0.0.1/db?host=192.168.1.2']:
        monkeypatch.setenv('DATABASE_URL', url)
        get_settings.cache_clear()
        with pytest.raises(ValueError):
            get_settings()
    get_settings.cache_clear()


def test_missing_and_other_owner_are_distinct_without_network_or_writes():
    db = MagicMock()
    db.get.return_value = None
    with pytest.raises(HTTPException) as missing:
        owned(db, 10, Principal(1, 'user'))
    assert missing.value.status_code == 404
    website = MagicMock(owner_id=2)
    db.get.return_value = website
    for role in ('user', 'admin'):
        with pytest.raises(HTTPException) as forbidden:
            owned(db, 10, Principal(1, role))
        assert forbidden.value.status_code == 403
    assert owned(db, 10, Principal(2, 'user')) is website
    db.commit.assert_not_called()


def test_partner_routers_receive_shared_validation_and_error_handlers():
    partner = APIRouter()

    @partner.get('/partner-test/{identifier}')
    def partner_route(identifier: int):
        raise HTTPException(403, 'admins only')

    with TestClient(main.create_app(partner_routers=(partner,))) as client:
        assert client.get('/partner-test/bad').status_code == 400
        response = client.get('/partner-test/1')
        assert response.status_code == 403
        assert response.json() == {'success': False, 'data': None, 'error': 'admins only'}
