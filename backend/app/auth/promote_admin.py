"""Promote an existing account through the local operator's database access."""
import argparse

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import update
from sqlalchemy.orm import Session

from ..database import get_engine
from ..models import User


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('email')
    args = parser.parse_args()
    try:
        address = validate_email(args.email, check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        parser.error('provide a valid account email')

    with Session(get_engine()) as db:
        result = db.execute(update(User).where(User.email == address).values(role='admin'))
        if result.rowcount != 1:
            parser.exit(1, 'No matching account. Register the demo user first.\n')
        db.commit()
    print('Account has the admin role.')


if __name__ == '__main__':
    main()
