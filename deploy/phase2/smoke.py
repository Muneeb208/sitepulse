"""Check the production frontend and API through the same Nginx origin."""

import argparse
import json
from html.parser import HTMLParser
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, build_opener


class FrontendAssets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == 'script' and attrs.get('type') == 'module':
            self.paths.append(attrs['src'])
        if tag == 'link' and attrs.get('rel') == 'stylesheet':
            self.paths.append(attrs['href'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('origin', nargs='?', default='http://192.168.51.10')
    parser.add_argument('--api-hostname', default='25051-api')
    parser.add_argument('--proxy-ip', default='192.168.51.10')
    args = parser.parse_args()
    origin = args.origin.rstrip('/')
    parsed = urlsplit(origin)
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
        parser.error('origin must be an HTTP(S) origin without a path or query')

    opener = build_opener(ProxyHandler({}))

    def get(path, code=200):
        try:
            response = opener.open(origin + path, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            if response.status != code:
                raise RuntimeError(f'{path}: expected HTTP {code}, received {response.status}')
            print(f'{path} -> HTTP {response.status}')
            return response.headers.get_content_type(), response.read()

    def check(condition, message):
        if not condition:
            raise RuntimeError(message)

    content_type, index = get('/')
    check(content_type == 'text/html' and b'<div id="app"></div>' in index, 'missing Vue entry point')
    for route in ('/login', '/register', '/password', '/websites'):
        check(get(route)[1] == index, f'{route}: SPA refresh did not return index.html')

    assets = FrontendAssets()
    assets.feed(index.decode())
    check(assets.paths, 'no production assets in index.html')
    for path in assets.paths:
        check(path.startswith('/assets/'), f'unexpected asset URL {path!r}')
        mime, body = get(path)
        expected = 'text/css' if path.endswith('.css') else ('text/javascript', 'application/javascript')
        check(bool(body) and (mime == expected if isinstance(expected, str) else mime in expected),
              f'{path}: wrong asset MIME type {mime}')

    mime, body = get('/api/v1/health')
    health = json.loads(body)
    check(mime == 'application/json' and health['success'] is True, 'health did not return success JSON')
    check(health['data']['hostname'] == args.api_hostname, 'health came from an unexpected API host')
    check(health['data']['database'] is True, 'API cannot reach its database')

    _, body = get('/api/v1/whoami')
    identity = json.loads(body)
    check(identity['success'] is True and identity['data']['client_ip'] == args.proxy_ip,
          'the API did not observe the expected Nginx TCP peer')

    _, body = get('/api/v1/auth/me', 401)
    check(json.loads(body)['success'] is False, 'logged-out profile did not return an error envelope')
    print('PASS: static routes and assets, proxied database health, TCP peer, and logged-out profile')


if __name__ == '__main__':
    main()
