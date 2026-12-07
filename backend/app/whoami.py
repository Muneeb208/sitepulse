from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from backend.network import classify_peer

from .config import get_settings
from .schemas import Envelope

router = APIRouter(prefix='/api/v1', tags=['network'])


class IdentityOut(BaseModel):
    client_ip: str
    server_ip: str
    classification: Literal['local', 'remote']


@router.get('/whoami', response_model=Envelope[IdentityOut])
def whoami(request: Request):
    if request.client is None:
        raise HTTPException(400, 'client address unavailable')
    client_ip = request.client.host
    server_ip = get_settings().server_ip
    try:
        classification = classify_peer(client_ip, server_ip)
    except ValueError:
        raise HTTPException(400, 'invalid client address') from None
    return Envelope(data=IdentityOut(client_ip=client_ip, server_ip=server_ip,
                                     classification=classification))
