"""Verify SitePulse authentication through the Phase 2 Nginx origin."""
import argparse
import http.cookiejar
import json
import platform
import secrets
import sys
import uuid
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import (HTTPRedirectHandler, HTTPCookieProcessor, ProxyHandler,
                            Request, build_opener)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('origin', nargs='?', default='http://192.168.51.10')
    args = parser.parse_args()
    origin = args.origin.rstrip('/')
    parsed = urlsplit(origin)
    if (parsed.scheme not in ('http', 'https') or not parsed.hostname or
            parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment):
        parser.error('provide an HTTP(S) origin without credentials, path or query')
    print('UTC:', datetime.now(timezone.utc).isoformat(timespec='seconds'), flush=True)
    print('Environment:', platform.system(), platform.machine(), 'Python', platform.python_version(), flush=True)
    print('Origin:', origin, flush=True)
    jar = http.cookiejar.CookieJar()
    opener = build_opener(ProxyHandler({}), NoRedirect(), HTTPCookieProcessor(jar))
    email = f'smoke-{uuid.uuid4().hex}@example.com'
    old = secrets.token_urlsafe(24)
    new = secrets.token_urlsafe(24)
    while old == new:
        new = secrets.token_urlsafe(24)
    checks = []
    def request(label, method, path, expected, payload=None, validate=None):
        req = Request(origin + '/api/v1/auth/' + path,
                      data=None if payload is None else json.dumps(payload).encode(),
                      headers={'Accept': 'application/json', 'Content-Type': 'application/json'},
                      method=method)
        try:
            try:
                response = opener.open(req, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                status = response.status
                if status != expected:
                    raise RuntimeError(f'expected HTTP {expected}, got {status}')
                if response.headers.get_content_type() != 'application/json':
                    raise RuntimeError('expected JSON content type')
                try:
                    body = json.loads(response.read())
                except (ValueError, UnicodeError):
                    raise RuntimeError('invalid JSON response') from None
                if not isinstance(body, dict) or body.get('success') is not (expected < 400):
                    raise RuntimeError('unexpected response envelope')
                if validate and not validate(body.get('data')):
                    raise RuntimeError('response identity did not match the disposable user')
            checks.append(label)
            print(f'PASS {label}: HTTP {status}', flush=True)
            return body.get('data')
        except (URLError, TimeoutError, OSError):
            raise ConnectionError('network request did not complete') from None
    def identity(data):
        return (isinstance(data, dict) and type(data.get('id')) is int and
                data['id'] > 0 and data.get('email') == email and data.get('role') == 'user')
    total = 10
    stage = 'preflight logged-out profile'
    try:
        request(stage, 'GET', 'me', 401)
        stage = 'registration'
        user = request(stage, 'POST', 'register', 201, {'email': email, 'password': old}, identity)
        def same_user(data):
            return identity(data) and data['id'] == user['id']
        stage = 'sign-in'
        request(stage, 'POST', 'login', 200, {'email': email, 'password': old}, same_user)
        stage = 'authenticated profile (user ID, email and role)'
        request(stage, 'GET', 'me', 200, validate=same_user)
        stage = 'password change'
        request(stage, 'POST', 'change-password', 200, {'current_password': old, 'new_password': new})
        stage = 'session ended after password change'
        request(stage, 'GET', 'me', 401)
        stage = 'old password rejected'
        request(stage, 'POST', 'login', 401, {'email': email, 'password': old})
        stage = 'new password accepted'
        request(stage, 'POST', 'login', 200, {'email': email, 'password': new}, same_user)
        stage = 'sign-out'
        request(stage, 'POST', 'logout', 200)
        stage = 'profile rejected after sign-out'
        request(stage, 'GET', 'me', 401)
    except ConnectionError:
        print(f'PENDING {stage}: network request did not complete; {len(checks)}/{total} verified.', flush=True)
        return 2
    except RuntimeError as error:
        print(f'FAIL {stage}: {error}; {len(checks)}/{total} verified.', flush=True)
        return 1
    print(f'PASS: {len(checks)}/{total} checks. Disposable account retained in the lab database; no credentials logged.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
