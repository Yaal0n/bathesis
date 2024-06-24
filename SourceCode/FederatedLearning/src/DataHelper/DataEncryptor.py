# DataHandler/DataEncryptor.py
from cryptography.fernet import Fernet

class Encryptor:
    def __init__(self, key: bytes):
        self.cipher = Fernet(key)

    def encrypt(self, data: bytes) -> bytes:
        return self.cipher.encrypt(data)

    def decrypt(self, encrypted_data: bytes) -> bytes:
        decrypted_data = self.cipher.decrypt(encrypted_data)
        return decrypted_data
