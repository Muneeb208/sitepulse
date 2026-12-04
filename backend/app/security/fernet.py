import os
from functools import lru_cache

from cryptography.fernet import Fernet
from dotenv import load_dotenv

from ..config import ROOT


@lru_cache(maxsize=1)
def configured_fernet() -> Fernet:
    load_dotenv(ROOT / '.env', override=False)
    try:
        return Fernet(os.environ['FERNET_KEY'])
    except (KeyError, ValueError) as error:
        raise RuntimeError('Configure a valid FERNET_KEY') from error


class FernetPhoneCipher:
    def encrypt(self, plaintext: str) -> str:
        return configured_fernet().encrypt(plaintext.encode('utf-8')).decode('ascii')

    def decrypt(self, ciphertext: str) -> str:
        return configured_fernet().decrypt(ciphertext.encode('ascii')).decode('utf-8')


phone_cipher = FernetPhoneCipher()
