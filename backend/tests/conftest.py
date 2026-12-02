import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from backend.app.database import Base, get_db, require_postgres16
from backend.app.main import create_app
from backend.app.models import User
from backend.app.ports import Principal


class TestOnlyCipher:
    """Test fixture only. Mahad supplies the production Fernet adapter."""
    __test__ = False

    def __init__(self):
        from cryptography.fernet import Fernet
        self.fernet = Fernet(Fernet.generate_key())

    def encrypt(self, plaintext):
        return self.fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext):
        return self.fernet.decrypt(ciphertext.encode()).decode()


@pytest.fixture
def api():
    """Real PostgreSQL only. Never touch tables in the user's default schema."""
    url = os.getenv('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL not set; PostgreSQL 16 integration not run')
    parsed = make_url(url)
    if parsed.drivername != 'postgresql+psycopg2' or parsed.host != '127.0.0.1' or parsed.query or not (parsed.database or '').endswith('_test'):
        pytest.fail('TEST_DATABASE_URL must be local psycopg2 and database name must end in _test')
    engine = create_engine(url, connect_args={'connect_timeout': 2})
    schema = 'sitepulse_test_' + uuid4().hex
    with engine.begin() as connection:
        require_postgres16(connection)
        connection.execute(CreateSchema(schema))
    isolated = engine.execution_options(schema_translate_map={None: schema})
    try:
        Base.metadata.create_all(isolated)
        with Session(isolated, expire_on_commit=False) as db:
            # Deliberately unusable passwords; no auth implementation or seed login.
            db.add_all([User(id=1, email='one@example.com', password_hash='test-only-unusable'),
                        User(id=2, email='two@example.com', password_hash='test-only-unusable'),
                        User(id=3, email='admin@example.com', password_hash='test-only-unusable', role='admin')])
            db.commit()
            principal = {'value': Principal(1, 'user')}

            def current_user():
                return principal['value']

            def database():
                try:
                    yield db
                except Exception:
                    db.rollback()
                    raise

            cipher = TestOnlyCipher()
            app = create_app(current_user_dependency=current_user, phone_cipher=cipher)
            app.dependency_overrides[get_db] = database
            with TestClient(app, raise_server_exceptions=False) as client:
                yield client, db, principal, cipher
    finally:
        with engine.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        engine.dispose()
