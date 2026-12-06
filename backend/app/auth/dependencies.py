import hmac

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..ports import Principal
from .tokens import COOKIE, jwt_secret, password_stamp, read_session


def authenticated_user(request: Request, db: Session) -> User:
    user_id, stamp = read_session(request.cookies.get(COOKIE))
    user = db.get(User, user_id)
    if user is None or not hmac.compare_digest(stamp, password_stamp(user.password_hash, jwt_secret())):
        raise HTTPException(401, 'not logged in')
    return user


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    return authenticated_user(request, db)


def require_user(user: User = Depends(current_user)) -> Principal:
    return Principal(id=user.id, role=user.role)
