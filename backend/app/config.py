"""Configuration only; never connect to a database while importing the app."""
import os
import socket
from dataclasses import dataclass
from functools import lru_cache
from ipaddress import ip_address
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    database_url: str
    server_hostname: str
    server_ip: str


@lru_cache
def get_settings() -> Settings:
    load_dotenv(ROOT / '.env', override=False)
    url = os.getenv('DATABASE_URL', 'postgresql+psycopg2://sitepulse@127.0.0.1:5432/sitepulse')
    parsed = make_url(url)
    if parsed.drivername != 'postgresql+psycopg2' or parsed.host != '127.0.0.1':
        raise ValueError('DATABASE_URL must use postgresql+psycopg2 and 127.0.0.1')
    if not parsed.username or not parsed.database:
        raise ValueError('DATABASE_URL must name an explicit user and database')
    if parsed.query:
        raise ValueError('Use discrete PostgreSQL settings; URL query overrides are not allowed')
    server_ip = os.getenv('SERVER_IP', '127.0.0.1')
    ip_address(server_ip)
    return Settings(url, os.getenv('SERVER_HOSTNAME', socket.gethostname()), server_ip)
