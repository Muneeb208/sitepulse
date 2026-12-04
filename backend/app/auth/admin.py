from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..middleware.roles import check_admin
from ..models import User
from ..schemas import Envelope
from .dependencies import current_user
from .router import UserOut

router = APIRouter(prefix='/api/v1/admin', tags=['admin'])


@router.get('/users', response_model=Envelope[list[UserOut]])
def users(user: User = Depends(current_user), db: Session = Depends(get_db)):
    check_admin(user)
    return Envelope(data=[UserOut.model_validate(row) for row in db.scalars(select(User).order_by(User.id))])
