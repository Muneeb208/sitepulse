from functools import lru_cache

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


@lru_cache
def get_engine():
    engine = create_engine(
        get_settings().database_url,
        pool_pre_ping=True, pool_size=5, max_overflow=5, pool_timeout=2,
        connect_args={'connect_timeout': 2, 'options': '-c statement_timeout=3000'},
    )

    @event.listens_for(engine, 'connect')
    def check_major(dbapi_connection, connection_record):
        if not 160000 <= dbapi_connection.server_version < 170000:
            dbapi_connection.close()
            raise RuntimeError('SitePulse requires PostgreSQL 16; connection refused')

    return engine


def get_db():
    with sessionmaker(bind=get_engine(), expire_on_commit=False)() as session:
        try:
            yield session
        except Exception:
            session.rollback()
            raise


def require_postgres16(connection):
    version = int(connection.scalar(text('SHOW server_version_num')))
    if not 160000 <= version < 170000:
        raise RuntimeError('SitePulse requires PostgreSQL 16; no schema changes were made')


def database_reachable() -> bool:
    try:
        with get_engine().connect() as connection:
            require_postgres16(connection)
            return connection.scalar(text('SELECT 1')) == 1
    except Exception:
        return False
