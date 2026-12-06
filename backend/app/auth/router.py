from typing import Annotated, Literal

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..schemas import Envelope
from .dependencies import current_user
from .tokens import clear_session, set_session

router = APIRouter(prefix='/api/v1/auth', tags=['auth'])
DUMMY_HASH = bcrypt.hashpw(b'sitepulse-unused-login-probe', bcrypt.gensalt())


def validate_length(value: SecretStr, minimum: int) -> SecretStr:
    password = value.get_secret_value()
    if len(password) < minimum or len(password.encode('utf-8')) > 72:
        raise ValueError(f'password must be at least {minimum} characters and at most 72 UTF-8 bytes')
    return value


def password_bytes(value: SecretStr) -> bytes:
    return value.get_secret_value().encode('utf-8')


class Credentials(BaseModel):
    model_config = ConfigDict(extra='forbid')
    email: Annotated[EmailStr, Field(max_length=254)]
    password: SecretStr

    @field_validator('email')
    @classmethod
    def normalize_email(cls, value):
        return value.lower()

    @field_validator('password')
    @classmethod
    def validate_password(cls, value):
        return validate_length(value, 1)


class Registration(Credentials):
    @field_validator('password')
    @classmethod
    def validate_new_password(cls, value):
        return validate_length(value, 8)


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra='forbid')
    current_password: SecretStr
    new_password: SecretStr

    @field_validator('current_password')
    @classmethod
    def validate_current(cls, value):
        return validate_length(value, 1)

    @field_validator('new_password')
    @classmethod
    def validate_new(cls, value):
        return validate_length(value, 8)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    role: Literal['user', 'admin']


@router.post('/register', status_code=201, response_model=Envelope[UserOut])
def register(body: Registration, db: Session = Depends(get_db)):
    hashed = bcrypt.hashpw(password_bytes(body.password), bcrypt.gensalt()).decode()
    user = User(email=body.email, password_hash=hashed, role='user')
    db.add(user)
    db.commit()
    return Envelope(data=UserOut.model_validate(user))


@router.post('/login', response_model=Envelope[UserOut])
def login(body: Credentials, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email))
    stored = user.password_hash.encode() if user else DUMMY_HASH
    try:
        valid = bcrypt.checkpw(password_bytes(body.password), stored)
    except ValueError:
        valid = False
    if user is None or not valid:
        raise HTTPException(401, 'invalid email or password')
    set_session(response, user)
    return Envelope(data=UserOut.model_validate(user))


@router.post('/logout', response_model=Envelope[None])
def logout(response: Response):
    clear_session(response)
    return Envelope(data=None)


@router.post('/change-password', response_model=Envelope[None])
def change_password(body: PasswordChange, response: Response,
                    user: User = Depends(current_user), db: Session = Depends(get_db)):
    previous = user.password_hash
    if not bcrypt.checkpw(password_bytes(body.current_password), previous.encode()):
        raise HTTPException(401, 'invalid current password')
    replacement = bcrypt.hashpw(password_bytes(body.new_password), bcrypt.gensalt()).decode()
    updated = db.execute(
        update(User).where(User.id == user.id, User.password_hash == previous)
        .values(password_hash=replacement)
    )
    if updated.rowcount != 1:
        raise HTTPException(401, 'not logged in')
    clear_session(response)
    db.commit()
    return Envelope(data=None)


@router.get('/me', response_model=Envelope[UserOut])
def me(user: User = Depends(current_user)):
    return Envelope(data=UserOut.model_validate(user))
