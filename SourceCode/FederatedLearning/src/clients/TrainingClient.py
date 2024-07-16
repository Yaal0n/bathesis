import logging
import time
from abc import ABC, abstractmethod
from typing import Dict, List

from cryptography.fernet import Fernet
import requests

import src
from src.communication_helper.CommunicationDataModels import RegisterClientRequest, StockData, TickerData
from src.communication_helper.DataEncryptor import Encryptor
from src.communication_helper.EClientType import EClientType
from src.exceptions.ClientRegistrationException import ClientRegistrationException

src.logging_config.setup_logging()
logger = logging.getLogger('TrainingClient')


class TrainingClient(ABC):

    def __init__(self, client_type: EClientType):
        self.client_id = None
        self.client_type = client_type
        self.encryption_key = Fernet.generate_key().decode('utf-8')

    def register_at_server(self,  hostname, port) -> str:
        try:
            payload = RegisterClientRequest(client_type=self.client_type,
                                            client_encryption_key=self.encryption_key).dict()

            logger.debug("EClientType of client_to_register: %s", self.client_type)

            registration_response = requests.post(
                f"{hostname}{port}/registerClient",
                json=payload
            )

            registration_response.raise_for_status()

            if registration_response.status_code == 200:
                data = registration_response.json()
                client_id = data.get("clientID")
                logger.info("Client %s with clientID %s registered successfully!", self.client_type,
                            client_id)
                return client_id
            else:
                logger.error("Failed to register client with EClientType %s. Status code: %s, Response: %s",
                             self.client_type, registration_response.status_code, registration_response.text)
                raise ClientRegistrationException(
                    f"Failed to register client with EClientType {self.client_type}. Response: {registration_response.text}")
        except requests.exceptions.HTTPError as http_err:
            logger.error("HTTP error occurred: %s", str(http_err))
            raise ClientRegistrationException(f"HTTP error occurred: {str(http_err)}")
        except requests.RequestException as e:
            logger.error("Request failed: %s", str(e))
            raise ClientRegistrationException(f"Request failed: {str(e)}")

    def get_training_data_from_server(self, hostname, port) -> Dict[
        str, List[StockData]]:  # TODO change exceptions
        try:
            response = requests.get(f"{hostname}{port}/{self.client_id}/getTrainingData")
            response.raise_for_status()
            data = response.json()

            client_encryptor = Encryptor(self.encryption_key)

            # Instantiate TickerData from the response JSON
            ticker_data = TickerData(**data)

            decrypted_data = {}

            for ticker, encrypted_stock_data in ticker_data.stock_data.items():
                decrypted_data_list = []

                # logger.debug("Received encrypted training data for client %s: %s", client.client_id, encrypted_stock_data)

                for price_data in encrypted_stock_data:
                    # logger.debug("Received encrypted price_data in training data: %s", price_data)
                    decrypted_date = client_encryptor.decrypt(price_data.encrypted_date)
                    decrypted_closing_price = client_encryptor.decrypt(price_data.encrypted_closing_price)
                    decrypted_opening_price = client_encryptor.decrypt(price_data.encrypted_opening_price)

                    try:
                        decrypted_closing_price = float(decrypted_closing_price)
                        decrypted_opening_price = float(decrypted_opening_price)
                    except ValueError as e:
                        logger.error("Failed to convert decrypted string to float: %s", str(e))
                        raise ClientRegistrationException(f"Invalid data format: {str(e)}")

                    decrypted_stock_data = StockData(
                        date=decrypted_date,
                        closing_price=decrypted_closing_price,
                        opening_price=decrypted_opening_price
                    )

                    decrypted_data_list.append(decrypted_stock_data)

                decrypted_data[ticker] = decrypted_data_list

                if len(decrypted_data) == 0:
                    logger.error("Received training data for client [%s] is empty!", self.client_id)
                else:
                    for ticker, stockdata in decrypted_data.items():
                        stockdata_amount = len(stockdata)
                        first_date = stockdata[0].date
                        last_date = stockdata[stockdata_amount - 1].date

                        logger.debug(
                            "Received training data for client [%s; %s]: {%s}: count=%d, first_date=%s, last_date=%s",
                            self.client_id, self.client_type, ticker, stockdata_amount, first_date, last_date)

            return decrypted_data
        except requests.exceptions.HTTPError as http_err:
            logger.error("HTTP error occurred: %s", str(http_err))
            raise ClientRegistrationException(f"HTTP error occurred: {str(http_err)}")
        except requests.RequestException as e:
            logger.error("Request failed: %s", str(e))
            raise ClientRegistrationException(f"Request failed: {str(e)}")

    @staticmethod
    def wait_for_training_data_ready(hostname: str, port: int):
        url = f"{hostname}{port}/training-data/status"
        while True:
            try:
                response = requests.get(url)
                response.raise_for_status()
                if response.json().get("status"):
                    break
            except requests.RequestException as e:
                # Log the exception if needed
                pass
            time.sleep(1)

    @abstractmethod
    def _initialize_local_database(self):
        pass

    @abstractmethod
    def _preprocess_training_data(self):
        pass

    @abstractmethod
    def _train_model(self):
        pass

    @abstractmethod
    def _send_training_data(self):
        pass

    def set_client_id(self, client_id):
        self.client_id = client_id

    @abstractmethod
    def process_training_data(self):
        pass
