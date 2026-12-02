import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import MonitoringResult, Website
from .monitoring import probe
from .ports import Principal, get_current_user, get_phone_cipher
from .schemas import Envelope, MonitoringOut, WebsiteCreate, WebsiteOut, WebsitePatch

router = APIRouter(prefix='/api/v1/websites', tags=['websites'])


def owned(db: Session, website_id: int, user: Principal) -> Website:
    website = db.get(Website, website_id)
    if website is None:
        raise HTTPException(404, 'website not found')
    if website.owner_id != user.id:
        raise HTTPException(403, 'website belongs to another user')
    return website


def serialize(website: Website, request: Request) -> dict:
    phone = None
    if website.contact_phone_encrypted is not None:
        phone = get_phone_cipher(request).decrypt(website.contact_phone_encrypted)
    return {key: getattr(website, key) for key in ('id', 'owner_id', 'name', 'url', 'created_at', 'updated_at')} | {'contact_phone': phone}


def fields(payload, request):
    values = payload.model_dump(exclude_unset=True)
    if 'contact_phone' in values:
        phone = values.pop('contact_phone')
        values['contact_phone_encrypted'] = None if phone is None else get_phone_cipher(request).encrypt(phone)
    return values


@router.post('', status_code=201, response_model=Envelope[WebsiteOut])
def create_website(payload: WebsiteCreate, request: Request, db: Session = Depends(get_db), user: Principal = Depends(get_current_user)):
    website = Website(owner_id=user.id, **fields(payload, request))
    db.add(website)
    db.commit()
    db.refresh(website)
    return Envelope(data=serialize(website, request))


@router.get('', response_model=Envelope[list[WebsiteOut]])
def list_websites(request: Request, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                  db: Session = Depends(get_db), user: Principal = Depends(get_current_user)):
    rows = db.scalars(select(Website).where(Website.owner_id == user.id).order_by(Website.id).offset(offset).limit(limit)).all()
    return Envelope(data=[serialize(row, request) for row in rows])


@router.get('/{website_id}', response_model=Envelope[WebsiteOut])
def get_website(website_id: int, request: Request, db: Session = Depends(get_db), user: Principal = Depends(get_current_user)):
    return Envelope(data=serialize(owned(db, website_id, user), request))


@router.patch('/{website_id}', response_model=Envelope[WebsiteOut])
def update_website(website_id: int, payload: WebsitePatch, request: Request, db: Session = Depends(get_db), user: Principal = Depends(get_current_user)):
    website = owned(db, website_id, user)
    for key, value in fields(payload, request).items():
        setattr(website, key, value)
    db.commit()
    db.refresh(website)
    return Envelope(data=serialize(website, request))


@router.delete('/{website_id}', response_model=Envelope[None])
def delete_website(website_id: int, db: Session = Depends(get_db), user: Principal = Depends(get_current_user)):
    db.delete(owned(db, website_id, user))
    db.commit()
    return Envelope(data=None)


@router.post('/{website_id}/check', status_code=201, response_model=Envelope[MonitoringOut])
def check_website(website_id: int, db: Session = Depends(get_db), user: Principal = Depends(get_current_user)):
    website = owned(db, website_id, user)
    checked_url = website.url
    # Release the read transaction before the bounded network request.
    db.rollback()
    result = asyncio.run(probe(checked_url))
    # Recheck ownership/existence after the network wait (concurrent delete).
    owned(db, website_id, user)
    row = MonitoringResult(website_id=website_id, checked_url=checked_url, **result.to_dict())
    db.add(row)
    db.commit()
    db.refresh(row)
    return Envelope(data=MonitoringOut.model_validate(row))


@router.get('/{website_id}/history', response_model=Envelope[list[MonitoringOut]])
def history(website_id: int, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
            db: Session = Depends(get_db), user: Principal = Depends(get_current_user)):
    owned(db, website_id, user)
    rows = db.scalars(select(MonitoringResult).where(MonitoringResult.website_id == website_id)
                      .order_by(MonitoringResult.checked_at.desc(), MonitoringResult.id.desc()).offset(offset).limit(limit)).all()
    return Envelope(data=[MonitoringOut.model_validate(row) for row in rows])
