"""
Data protection service. Sits above security/encryption.py and
adds classification-aware behavior: RESTRICTED/CONFIDENTIAL data
is always encrypted at rest, PUBLIC/INTERNAL is not (to avoid
unnecessary overhead/complexity), per the "do not store plaintext
secrets unnecessarily" instruction.
"""

from models.resource import DataClassification
from security.encryption import EncryptionService

CLASSIFICATIONS_REQUIRING_ENCRYPTION = {
    DataClassification.CONFIDENTIAL,
    DataClassification.RESTRICTED,
}


class DataProtectionService:
    def __init__(self, encryption_service: EncryptionService | None = None):
        self.encryption_service = encryption_service or EncryptionService()

    def requires_encryption(self, classification: DataClassification) -> bool:
        return classification in CLASSIFICATIONS_REQUIRING_ENCRYPTION

    def protect(self, value: str, classification: DataClassification) -> tuple[str, bool]:
        """
        Returns (stored_value, was_encrypted). If the classification
        does not require encryption, the value is returned unchanged.
        """
        if self.requires_encryption(classification):
            return self.encryption_service.encrypt(value), True
        return value, False

    def reveal(self, stored_value: str, was_encrypted: bool) -> str:
        if was_encrypted:
            return self.encryption_service.decrypt(stored_value)
        return stored_value


data_protection_service = DataProtectionService()
