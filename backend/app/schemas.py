import ipaddress
import re
from datetime import datetime
from typing import Any, Generic, TypeVar
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

T = TypeVar('T')


class Envelope(BaseModel, Generic[T]):
    success: bool = True
    data: T | None = None
    error: str | None = None


def normalize_url(value: Any) -> str:
    if not isinstance(value, str) or len(value) > 2048:
        raise ValueError('URL must be a string of at most 2048 characters')
    if any(ord(c) < 33 for c in value) or '\\' in value:
        raise ValueError('URL cannot contain whitespace, controls or backslashes')
    parsed = urlsplit(value)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        raise ValueError('Only absolute HTTP and HTTPS URLs are allowed')
    if parsed.username is not None or parsed.password is not None or parsed.fragment:
        raise ValueError('URL credentials and fragments are not allowed')
    if parsed.port not in (None, 80 if parsed.scheme == 'http' else 443):
        raise ValueError('Only the default HTTP/HTTPS port is allowed')
    host = parsed.hostname.lower().rstrip('.')
    if '%' in host or host == 'localhost' or host.endswith(('.localhost', '.local', '.internal')):
        raise ValueError('Only public Internet targets are allowed')
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        if not re.fullmatch(r'[a-zA-Z0-9.-]+', host) or '.' not in host:
            raise ValueError('Use a public ASCII DNS hostname or IP address')
        if any(not label or len(label) > 63 or label.startswith('-') or label.endswith('-') for label in host.split('.')):
            raise ValueError('Invalid hostname')
    else:
        require_public_ip(str(address))
    normalized = str(HttpUrl(value))
    if len(normalized) > 2048:
        raise ValueError('Normalized URL exceeds 2048 characters')
    # Pydantic may canonicalize unusual numeric IPv4 input; recheck its host.
    normalized_host = urlsplit(normalized).hostname
    try:
        address = ipaddress.ip_address(normalized_host)
    except ValueError:
        pass
    else:
        require_public_ip(str(address))
    return normalized


def require_public_ip(value: str) -> str:
    address = ipaddress.ip_address(value)
    if not address.is_global or address.is_multicast or address.is_reserved:
        raise ValueError('Target resolves to a non-public address')
    if isinstance(address, ipaddress.IPv6Address):
        if address.is_site_local or address.ipv4_mapped or address.sixtofour or address.teredo or address in ipaddress.ip_network('64:ff9b::/96'):
            raise ValueError('IPv6 transition addresses are not allowed')
    return str(address)


class WebsiteCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    url: str
    contact_phone: str | None = Field(default=None, min_length=7, max_length=30, pattern=r'^\+?[0-9 ()-]+$')

    @field_validator('url', mode='before')
    @classmethod
    def public_url(cls, value):
        return normalize_url(value)


class WebsitePatch(WebsiteCreate):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    url: str | None = None

    @model_validator(mode='after')
    def nonempty(self):
        if not self.model_fields_set:
            raise ValueError('Provide at least one field')
        for key in ('name', 'url'):
            if key in self.model_fields_set and getattr(self, key) is None:
                raise ValueError(f'{key} cannot be null')
        return self


class WebsiteOut(BaseModel):
    id: int
    owner_id: int
    name: str
    url: str
    contact_phone: str | None
    created_at: datetime
    updated_at: datetime


class MonitoringOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    website_id: int
    checked_url: str
    checked_at: datetime
    available: bool
    resolved_ips: list[str]
    ip_address: str | None
    http_status: int | None
    response_time_ms: float
    error: str | None


class HealthOut(BaseModel):
    hostname: str
    ip: str
    database: bool
