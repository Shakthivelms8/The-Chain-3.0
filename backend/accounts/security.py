from cryptography.fernet import Fernet
import base64
import hashlib
import os

# 🔑 Load secret from environment
SECRET_KEY = os.environ.get("JOURNAL_SECRET_KEY")

if not SECRET_KEY:
    raise ValueError("JOURNAL_SECRET_KEY is not set in environment variables")


def _get_fernet():
    # Convert your secret into a valid Fernet key
    key = hashlib.sha256(SECRET_KEY.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def encrypt_text(text: str) -> bytes:
    f = _get_fernet()
    return f.encrypt(text.encode("utf-8"))


def decrypt_text(token: bytes) -> str:
    f = _get_fernet()
    return f.decrypt(token).decode("utf-8")

def safe_decrypt(token: bytes) -> str:
    try:
        return decrypt_text(token)
    except Exception:
        # fallback for old plain text journals
        try:
            return token.decode("utf-8")
        except:
            return ""