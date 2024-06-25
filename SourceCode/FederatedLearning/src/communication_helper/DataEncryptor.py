from cryptography.fernet import Fernet


class Encryptor:
    """
    A class for encrypting and decrypting data using the Fernet symmetric encryption.

    Attributes:
        cipher (Fernet): An instance of Fernet initialized with the provided key.
    """
    def __init__(self, key: bytes):
        """
        Initializes the Encryptor with a given key.

        Args:
            key (bytes): The encryption key to use. Must be 32 url-safe base64-encoded bytes.
        """
        self.cipher = Fernet(key)

    def encrypt(self, data: bytes) -> bytes:
        """
        Encrypts the provided data.

        Args:
            data (bytes): The plaintext data to encrypt.

        Returns:
            bytes: The encrypted data.
        """
        return self.cipher.encrypt(data)

    def decrypt(self, encrypted_data: bytes) -> bytes:
        """
        Decrypts the provided encrypted data.

        Args:
            encrypted_data (bytes): The encrypted data to decrypt.

        Returns:
            bytes: The decrypted (plaintext) data.
        """
        decrypted_data = self.cipher.decrypt(encrypted_data)
        return decrypted_data
