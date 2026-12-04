import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import HTTPException, Response

from ..config import ROOT

COOKIE = 'token'
LIFETIME = timedelta(minutes=20)


def jwt_secret() -> bytes:
    load_dotenv(ROOT / '.env', override=False)
    value = os.getenv('JWT_SECRET', '').encode()
    if len(value) < 32:
        raise RuntimeError('Configure JWT_SECRET with at least 32 bytes')
    return value


def cookie_flags():
    load_dotenv(ROOT / '.env', override=False)
    secure = os.getenv('COOKIE_SECURE', 'false').strip().lower()
    if secure not in {'true', 'false'}:
        raise RuntimeError('COOKIE_SECURE must be true or false')
    return {'httponly': True, 'samesite': 'strict', 'secure': secure == 'true', 'path': '/'}


def password_stamp(password_hash: str, secret: bytes) -> str:
    return hmac.digest(secret, b'sitepulse-password-v1\0' + password_hash.encode(), 'sha256').hex()


def set_session(response: Response, user):
    secret = jwt_secret()
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {'sub': str(user.id), 'iat': now, 'exp': now + LIFETIME,
         'pwd': password_stamp(user.password_hash, secret)},
        secret, algorithm='HS256',
    )
    response.set_cookie(COOKIE, token, max_age=int(LIFETIME.total_seconds()), **cookie_flags())


def clear_session(response: Response):
    response.delete_cookie(COOKIE, **cookie_flags())


def read_session(token: str | None) -> tuple[int, str]:
    if token:
        secret = jwt_secret()
        try:
            claims = jwt.decode(
                token, secret, algorithms=['HS256'],
                options={'require': ['sub', 'iat', 'exp', 'pwd']},
            )
            subject = claims['sub']
            stamp = claims['pwd']
            if (subject.isascii() and subject.isdecimal() and len(subject) <= 10
                    and isinstance(stamp, str) and stamp.isascii() and len(stamp) == 64):
                user_id = int(subject)
                if 0 < user_id <= 2_147_483_647:
                    return user_id, stamp
        except jwt.InvalidTokenError:
            pass
    raise HTTPException(401, 'not logged in')
