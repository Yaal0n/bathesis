import pickle

from cryptography.fernet import Fernet


class Encryptor:
    """
    A class for encrypting and decrypting data using the Fernet symmetric encryption.

    Attributes:
        cipher (Fernet): An instance of Fernet initialized with the provided key.
    """
    def __init__(self, key: str):
        """
        Initializes the Encryptor with a given key.

        Args:
            key (str): The encryption key to use. Must be 32 url-safe base64-encoded bytes.
        """
        self.cipher = Fernet(key)

    def encrypt(self, data: str) -> str:
        """
        Encrypts the provided data.

        Args:
            data (str): The plaintext data to encrypt.

        Returns:
            str: The encrypted data.
        """
        encrypted_data = self.cipher.encrypt(data.encode())
        return encrypted_data.decode()

    def decrypt(self, encrypted_data: str) -> str:
        """
        Decrypts the provided encrypted data.

        Args:
            encrypted_data (str): The encrypted data to decrypt.

        Returns:
            str: The decrypted (plaintext) data.
        """
        decrypted_data = self.cipher.decrypt(encrypted_data.encode())
        return decrypted_data.decode()

    def serialize_model_weights(self, model_weights):
        return pickle.dumps(model_weights)

    def deserialize_model_weights(self, serialized_weights):
        return pickle.loads(serialized_weights)