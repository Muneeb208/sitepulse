from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
import pytest
from cryptography.fernet import Fernet, InvalidToken
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from backend.app.auth.tokens import jwt_secret
from backend.app.database import get_db
from backend.app.middleware import roles
from backend.app.models import User, Website
from backend.app.security.fernet import configured_fernet, phone_cipher
from backend.app.team_app import app

AUTH = '/api/v1/auth'
ADMIN = '/api/v1/admin/users'
WEBSITES = '/api/v1/websites'
ACCOUNT = {'email': 'Mahad@example.com', 'password': 'fixture-password'}


@pytest.fixture
def secrets(monkeypatch):
    monkeypatch.setenv('JWT_SECRET', 'pytest-fixture-only-secret-at-least-32-bytes')
    monkeypatch.setenv('FERNET_KEY', Fernet.generate_key().decode())
    monkeypatch.setenv('COOKIE_SECURE', 'false')
    configured_fernet.cache_clear()
    yield
    configured_fernet.cache_clear()


@pytest.fixture
def integrated(api, secrets, monkeypatch):
    baseline_client, db, _, _ = api
    db.execute(delete(User))
    db.commit()
    database = baseline_client.app.dependency_overrides[get_db]
    monkeypatch.setitem(app.dependency_overrides, get_db, database)
    monkeypatch.setattr(roles, 'get_db', database)
    with TestClient(app) as client:
        yield client, db


def test_unauthenticated_and_invalid_tokens(secrets):
    now = datetime.now(timezone.utc)
    claims = {'sub': '1', 'iat': now - timedelta(minutes=21),
              'exp': now - timedelta(minutes=1), 'pwd': 'a' * 64}
    expired = jwt.encode(claims, jwt_secret(), algorithm='HS256')
    forged = jwt.encode(claims, 'unrelated-fixture-key-that-is-32-bytes', algorithm='HS256')
    with TestClient(app) as client:
        for token in (None, 'malformed', forged, expired):
            if token is not None:
                client.cookies.set('token', token)
            for route in (AUTH + '/me', ADMIN, WEBSITES):
                response = client.get(route)
                assert response.status_code == 401
                assert response.json() == {'success': False, 'data': None, 'error': 'not logged in'}


def test_fernet_round_trip_and_tampering(secrets):
    plaintext = '+92 300 123 4567'
    encrypted = phone_cipher.encrypt(plaintext)
    assert plaintext not in encrypted
    assert phone_cipher.decrypt(encrypted) == plaintext
    with pytest.raises(InvalidToken):
        phone_cipher.decrypt('invalid-fixture-ciphertext')


def test_registration_roles_cookie_and_website_cipher(integrated):
    client, db = integrated
    for payload in (dict(ACCOUNT, role='admin'), dict(ACCOUNT, password='abc'),
                    dict(ACCOUNT, password='💡' * 19), dict(ACCOUNT, email='invalid')):
        assert client.post(AUTH + '/register', json=payload).status_code == 400
    joined = client.post(AUTH + '/register', json=ACCOUNT)
    assert joined.status_code == 201
    user = joined.json()['data']
    assert user == {'id': user['id'], 'email': 'mahad@example.com', 'role': 'user'}
    assert client.post(AUTH + '/register', json=ACCOUNT).status_code == 400
    assert client.post(AUTH + '/login', json=dict(ACCOUNT, password='wrong')).status_code == 401
    login = client.post(AUTH + '/login', json=ACCOUNT)
    assert login.status_code == 200
    cookie = login.headers['set-cookie'].lower()
    assert all(flag in cookie for flag in ('httponly', 'samesite=strict', 'path=/', 'max-age=1200'))
    assert '; secure' not in cookie
    assert client.get(AUTH + '/me').json()['data'] == user
    assert client.get(ADMIN).status_code == 403
    assert bcrypt.checkpw(ACCOUNT['password'].encode(), db.get(User, user['id']).password_hash.encode())

    phone = '+923001234567'
    payload = {'name': 'Example', 'url': 'https://example.com', 'contact_phone': phone}
    website = client.post(WEBSITES, json=payload)
    assert website.status_code == 201
    website_id = website.json()['data']['id']
    assert client.get(f'{WEBSITES}/{website_id}').json()['data']['contact_phone'] == phone
    stored = db.get(Website, website_id).contact_phone_encrypted
    assert stored != phone
    assert phone_cipher.decrypt(stored) == phone

    db.get(User, user['id']).role = 'admin'
    db.commit()
    admin = client.get(ADMIN)
    assert admin.status_code == 200
    assert admin.json()['data'] == [dict(user, role='admin')]
    db.get(User, user['id']).role = 'user'
    db.commit()
    assert client.get(ADMIN).status_code == 403


def test_change_password_revokes_previous_token_and_logout_clears_cookie(integrated):
    client, db = integrated
    assert client.post(AUTH + '/register', json=ACCOUNT).status_code == 201
    assert client.post(AUTH + '/login', json=ACCOUNT).status_code == 200
    old_token = client.cookies.get('token')
    payload = {'current_password': ACCOUNT['password'], 'new_password': 'replacement-fixture'}
    assert client.post(AUTH + '/change-password', json=dict(payload, current_password='wrong')).status_code == 401
    assert client.post(AUTH + '/change-password', json=payload).status_code == 200
    assert client.get(AUTH + '/me', headers={'Cookie': f'token={old_token}'}).status_code == 401
    assert client.post(AUTH + '/login', json=ACCOUNT).status_code == 401
    assert client.post(AUTH + '/login', json=dict(ACCOUNT, password=payload['new_password'])).status_code == 200
    assert db.scalar(select(User)).password_hash.startswith('$2')
    logout = client.post(AUTH + '/logout')
    assert logout.status_code == 200
    assert 'max-age=0' in logout.headers['set-cookie'].lower()
    assert client.get(AUTH + '/me').status_code == 401
