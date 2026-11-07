import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException

from src.settings import settings


class SealingUnavailableError(HTTPException):
    def __init__(self) -> None:
        super().__init__(503, "ENCRYPTION_KEY is not set, so Meelu cannot store secrets.")


def _fernet() -> Fernet:
    if not settings.encryption_key:
        raise SealingUnavailableError()
    digest = hashlib.sha256(settings.encryption_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def seal(plain: str) -> str:
    return _fernet().encrypt(plain.encode("utf-8")).decode("ascii")


def unseal(token: str) -> str | None:
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except InvalidToken:
        return None
