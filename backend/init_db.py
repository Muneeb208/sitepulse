"""Explicit first-run schema creation; refuses any PostgreSQL major but 16."""
from .app.database import Base, get_engine, require_postgres16
from .app import models  # noqa: F401 - registers the three tables


def main():
    with get_engine().begin() as connection:
        require_postgres16(connection)
        Base.metadata.create_all(connection)
    print('PostgreSQL 16 schema ready: users, websites, monitoring_results')


if __name__ == '__main__':
    main()
