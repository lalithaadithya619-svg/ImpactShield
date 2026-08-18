"""
Low-level cryptographic primitives.

Uses the `cryptography` library's Fernet implementation, which is
authenticated symmetric encryption (AES-128 in CBC mode + HMAC,
under the hood) with a simple, hard-to-misuse API. No custom
cryptography is implemented here, per spec.

KeyManager is intentionally a thin abstraction over "give me the
active key" / "give me a key by id". Today it reads from an
environment variable or generates a local dev key on first run.
Swapping to AWS KMS / HashiCorp Vault / an HSM later means
replacing the body of KeyManager only — nothing else in the
codebase touches key material directly.
"""

import os
from pathlib import Path
from cryptography.fernet import Fernet


class KeyManager:
    """
    Abstraction over key storage and retrieval.

    Current implementation: a single symmetric key persisted to a
    local file for dev/demo purposes (NOT for production use).

    To integrate an enterprise KMS/HSM:
      - implement get_active_key() to fetch the current key material
        from the external system
      - implement get_key(key_id) for key rotation / historical
        decryption support
      - everything else in EncryptionService is unaffected
    """

    _DEV_KEY_PATH = Path(__file__).resolve().parent.parent / ".dev_key"

    def __init__(self):
        self._key = self._load_or_create_dev_key()

    def _load_or_create_dev_key(self) -> bytes:
        env_key = os.environ.get("RANSOMSHIELD_ENCRYPTION_KEY")
        if env_key:
            return env_key.encode()

        if self._DEV_KEY_PATH.exists():
            return self._DEV_KEY_PATH.read_bytes()

        key = Fernet.generate_key()
        self._DEV_KEY_PATH.write_bytes(key)
        return key

    def get_active_key(self) -> bytes:
        """Return the currently active symmetric key."""
        return self._key

    def get_key(self, key_id: str) -> bytes:
        """
        Placeholder for multi-key / rotation support. Currently
        there is only one active key, so key_id is ignored. A real
        KMS-backed implementation would look up key material by id.
        """
        return self._key


class EncryptionService:
    """
    Application-facing encryption/decryption service. Application
    code should depend on this class, never on Fernet or KeyManager
    directly, so the underlying crypto/key backend can change without
    touching callers.
    """

    def __init__(self, key_manager: KeyManager | None = None):
        self.key_manager = key_manager or KeyManager()
        self._fernet = Fernet(self.key_manager.get_active_key())

    def encrypt(self, plaintext: str) -> str:
        if plaintext is None:
            raise ValueError("Cannot encrypt None")
        token = self._fernet.encrypt(plaintext.encode())
        return token.decode()

    def decrypt(self, ciphertext: str) -> str:
        if ciphertext is None:
            raise ValueError("Cannot decrypt None")
        plaintext = self._fernet.decrypt(ciphertext.encode())
        return plaintext.decode()
