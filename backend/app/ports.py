"""Integration boundary. Mahad implements auth and Fernet in his own files."""
from dataclasses import dataclass
from typing import Protocol

from fastapi import HTTPException, Request


@dataclass(frozen=True)
class Principal:
    id: int
    role: str


class PhoneCipher(Protocol):
    def encrypt(self, plaintext: str) -> str: ...
    def decrypt(self, ciphertext: str) -> str: ...


def get_current_user() -> Principal:
    # Secure default: no mock login, user-id header or development bypass.
    raise HTTPException(401, 'not logged in')


def get_phone_cipher(request: Request) -> PhoneCipher:
    cipher = request.app.state.phone_cipher
    if cipher is None:
        raise HTTPException(500, 'phone encryption integration is not configured')
    return cipher
