"""Run the full suite using the dedicated _test database, without printing secrets."""
import os
import subprocess
import sys

from sqlalchemy.engine import make_url

from backend.app.config import ROOT, get_settings


def main():
    if not os.getenv('TEST_DATABASE_URL'):
        url = make_url(get_settings().database_url)
        test_database = url.database if url.database.endswith('_test') else url.database + '_test'
        os.environ['TEST_DATABASE_URL'] = url.set(database=test_database).render_as_string(hide_password=False)
    print('Running full suite against the dedicated PostgreSQL 16 test database.', flush=True)
    return subprocess.call([sys.executable, '-m', 'pytest', '-q', '-ra', *sys.argv[1:]], cwd=ROOT)


if __name__ == '__main__':
    raise SystemExit(main())
