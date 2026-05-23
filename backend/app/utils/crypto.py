from cryptography.fernet import Fernet

from app.core.config import get_settings


def _get_fernet() -> Fernet:
    settings = get_settings()
    key = settings.encryption_key.encode() if settings.encryption_key else Fernet.generate_key()
    return Fernet(key)


def encrypt_value(plaintext: str) -> bytes:
    f = _get_fernet()
    return f.encrypt(plaintext.encode())


def decrypt_value(ciphertext: bytes) -> str:
    f = _get_fernet()
    return f.decrypt(ciphertext).decode()
