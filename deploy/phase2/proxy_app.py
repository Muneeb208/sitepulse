"""Log the separate TCP peer and Nginx client address for the lab demo."""

import logging
from ipaddress import ip_address

from backend.app.team_app import app as team_app

logger = logging.getLogger('gunicorn.error')
web_peer = '192.168.51.10'


async def app(scope, receive, send):
    if scope['type'] == 'http' and scope['method'] == 'GET' and scope['path'] == '/api/v1/whoami':
        client = scope.get('client')
        peer = client[0] if client else None
        if peer == web_peer:
            # Nginx overwrites X-Real-IP. Only record one valid IP from that peer.
            real_headers = [value for name, value in scope['headers'] if name == b'x-real-ip']
            real_ip = None
            if len(real_headers) == 1:
                try:
                    real_ip = str(ip_address(real_headers[0].decode('ascii')))
                except (UnicodeDecodeError, ValueError):
                    pass
            logger.info('whoami tcp_peer=%s x_real_ip=%s', peer, real_ip or 'unavailable')
    await team_app(scope, receive, send)
