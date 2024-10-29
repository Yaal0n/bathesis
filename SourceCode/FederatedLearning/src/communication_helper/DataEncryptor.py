import base64
import pickle


from cryptography.fernet import Fernet

from src.communication_helper.CommunicationDataModels import TickerData, StockData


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

    def encrypt_weights(self, data: bytes) -> str:
        """
        Encrypts the provided data.

        Args:
            data (bytes): The plaintext data to encrypt.

        Returns:
            str: The encrypted data.
        """
        encrypted_data = self.cipher.encrypt(data)
        encoded_data = base64.urlsafe_b64encode(encrypted_data).decode('utf-8')
        return encoded_data

    def decrypt_weights(self, encrypted_data: str) -> bytes:
        """
        Decrypts the provided encrypted data.

        Args:
            encrypted_data (str): The encrypted data to decrypt.

        Returns:
            bytes: The decrypted (plaintext) data.
        """
        decoded_data = base64.urlsafe_b64decode(encrypted_data.encode('utf-8'))
        decrypted_data = self.cipher.decrypt(decoded_data)
        return decrypted_data

    def serialize_model_weights(self, model_weights):
        """
        Serializes the model weights using TensorFlow's serialization.

        Args:
            model_weights: The model weights to serialize.

        Returns:
            list: A list of serialized weights as strings.
        """
        return pickle.dumps(model_weights)

    def deserialize_model_weights(self, serialized_weights):
        """
        Deserializes the model weights using TensorFlow's deserialization.

        Args:
            serialized_weights: The serialized model weights as strings.

        Returns:
            list: A list of deserialized weights.
        """
        return pickle.loads(serialized_weights)

    def decrypt_TickerData_to_StockData(self, tickerdata: TickerData):
        """
        Decrypts TickerData to a dictionary of StockData.

        Args:
            tickerdata (TickerData): The encrypted ticker data.

        Returns:
            dict: A dictionary of decrypted StockData.
        """
        decrypted_data = {}

        for ticker, stock_data_list in tickerdata.stock_data.items():
            decrypted_stock_data = []

            for price_data in stock_data_list:
                decrypted_date = self.decrypt(price_data.encrypted_date)
                decrypted_opening_price = self.decrypt(price_data.encrypted_opening_price)
                decrypted_closing_price = self.decrypt(price_data.encrypted_closing_price)
                decrypted_lowest_price = self.decrypt(price_data.encrypted_lowest_price)
                decrypted_highest_price = self.decrypt(price_data.encrypted_highest_price)
                decrypted_volume = self.decrypt(price_data.encrypted_volume)

                decrypted_stock_data.append(
                    StockData(
                        date=decrypted_date,
                        closing_price=float(decrypted_closing_price),
                        opening_price=float(decrypted_opening_price),
                        highest_price=float(decrypted_highest_price),
                        lowest_price=float(decrypted_lowest_price),
                        volume=float(decrypted_volume)
                    )
                )
            decrypted_data[ticker] = decrypted_stock_data

        return decrypted_data


