
import time
from abc import ABC, abstractmethod
from typing import Dict, List, Union, Tuple

from cryptography.fernet import Fernet
import requests

import logging
import src.logging_config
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

    def _send_to_server(self, endpoint: str, payload: dict):
        response = requests.post(endpoint, json=payload)
        if response.status_code == 200:
            logger.info("Data sent successfully to endpoint %s", endpoint)
        else:
            logger.error(f"Failed to send data. Status code: {response.status_code}")

    def register_at_server(self, hostname, port) -> str:
        try:
            registration_request = RegisterClientRequest(client_type=self.client_type,
                                                         client_encryption_key=self.encryption_key).dict()

            if self.client_id:
                registration_request['client_id'] = self.client_id

            logger.debug("EClientType of client_to_register: %s", self.client_type)

            registration_response = requests.post(
                f"{hostname}{port}/clients",
                json=registration_request
            )

            readable_response = registration_response.json()
            client_id = readable_response.get("clientID")
            logger.info("Client [%s, %s] registered successfully at %s%s", client_id, self.client_type, hostname, port)

            return client_id
        except ClientRegistrationException as e:
            logger.error("Failed to register client [%s, %s]: %s", self.client_id,
                         self.client_type, str(e))
            raise ClientRegistrationException(
                f"Failed to register client [{self.client_id}, {self.client_type}]: {str(e)}")

    # def get_stock_data_from_server(self, hostname, port) -> Dict[str, List[StockData]]:  # TODO change exceptions
    #     try:
    #         response = requests.get(f"{hostname}{port}/training-data/{self.client_id}")
    #         response.raise_for_status()
    #         received_data = response.json()
    #
    #         client_encryptor = Encryptor(self.encryption_key)
    #
    #         ticker_data = TickerData(**received_data)
    #
    #         decrypted_ticker_data = {}
    #
    #         for ticker, encrypted_stock_data in ticker_data.stock_data.items():
    #             decrypted_stockdata_list = []
    #
    #             #logger.debug("Received encrypted training data for client %s: %s", self.client_id, encrypted_stock_data)
    #
    #             for price_data in encrypted_stock_data:
    #                 # logger.debug("Received encrypted price_data in training data: %s", price_data)
    #                 decrypted_date = client_encryptor.decrypt(price_data.encrypted_date)
    #                 decrypted_closing_price = client_encryptor.decrypt(price_data.encrypted_closing_price)
    #                 decrypted_opening_price = client_encryptor.decrypt(price_data.encrypted_opening_price)
    #                 decrypted_highest_price = client_encryptor.decrypt(price_data.encrypted_highest_price)
    #                 decrypted_lowest_price = client_encryptor.decrypt(price_data.encrypted_lowest_price)
    #                 decrypted_volume = client_encryptor.decrypt(price_data.encrypted_volume)
    #
    #                 try:
    #                     decrypted_closing_price = float(decrypted_closing_price)
    #                     decrypted_opening_price = float(decrypted_opening_price)
    #                     decrypted_highest_price = float(decrypted_highest_price)
    #                     decrypted_lowest_price = float(decrypted_lowest_price)
    #                     decrypted_volume = float(decrypted_volume)
    #                 except ValueError as e:
    #                     logger.error("Failed to convert decrypted string to float: %s", str(e))
    #                     raise ClientRegistrationException(f"Invalid data format: {str(e)}")
    #
    #                 decrypted_stock_data = StockData(
    #                     date=decrypted_date,
    #                     closing_price=decrypted_closing_price,
    #                     opening_price=decrypted_opening_price,
    #                     highest_price=decrypted_highest_price,
    #                     lowest_price=decrypted_lowest_price,
    #                     volume=decrypted_volume
    #                 )
    #
    #                 decrypted_stockdata_list.append(decrypted_stock_data)
    #
    #             decrypted_ticker_data[ticker] = decrypted_stockdata_list
    #
    #             if len(decrypted_ticker_data) == 0:
    #                 logger.error("Received training data for client [%s] is empty!", self.client_id)
    #             else:
    #                 for ticker, stockdata in decrypted_ticker_data.items():
    #                     stockdata_amount = len(stockdata)
    #                     first_date = stockdata[0].date
    #                     last_date = stockdata[stockdata_amount - 1].date
    #
    #                     logger.debug(
    #                         "Received training data for client [%s; %s]: {%s}: count=%d, first_date=%s, last_date=%s",
    #                         self.client_id, self.client_type, ticker, stockdata_amount, first_date, last_date)
    #
    #         return decrypted_ticker_data
    #     except requests.exceptions.HTTPError as http_err:
    #         logger.error("HTTP error occurred while getting training data from server for Client [%s, %s]: %s",
    #                      self.client_id, self.client_type, str(http_err))
    #         raise ClientRegistrationException(
    #             f"HTTP error occurred while getting training data from server for Client [{self.client_id}, {self.client_type}]: {str(http_err)}")
    #     except requests.RequestException as e:
    #         logger.error("Request failed while getting training data from server for Client [%s, %s]: %s",
    #                      self.client_id, self.client_type, str(e))
    #         raise ClientRegistrationException(
    #             f"Request failed while getting training data from server for Client [{self.client_id}, {self.client_type}]: {str(e)}")

    def get_stock_data_from_server(self, hostname, port) -> Union[
        Dict[str, List[StockData]], Tuple[Dict[str, List[StockData]], Dict[str, List[StockData]]]]:
        try:
            response = requests.get(f"{hostname}{port}/training-data/{self.client_id}")
            response.raise_for_status()
            received_data = response.json()

            client_encryptor = Encryptor(self.encryption_key)

            def decrypt_stock_data(encrypted_stock_data):
                decrypted_stockdata_list = []
                for price_data in encrypted_stock_data:
                    decrypted_date = client_encryptor.decrypt(price_data['encrypted_date'])
                    decrypted_closing_price = client_encryptor.decrypt(price_data['encrypted_closing_price'])
                    decrypted_opening_price = client_encryptor.decrypt(price_data['encrypted_opening_price'])
                    decrypted_highest_price = client_encryptor.decrypt(price_data['encrypted_highest_price'])
                    decrypted_lowest_price = client_encryptor.decrypt(price_data['encrypted_lowest_price'])
                    decrypted_volume = client_encryptor.decrypt(price_data['encrypted_volume'])

                    try:
                        decrypted_closing_price = float(decrypted_closing_price)
                        decrypted_opening_price = float(decrypted_opening_price)
                        decrypted_highest_price = float(decrypted_highest_price)
                        decrypted_lowest_price = float(decrypted_lowest_price)
                        decrypted_volume = float(decrypted_volume)
                    except ValueError as e:
                        logger.error("Failed to convert decrypted string to float: %s", str(e))
                        raise ClientRegistrationException(f"Invalid data format: {str(e)}")

                    decrypted_stock_data = StockData(
                        date=decrypted_date,
                        closing_price=decrypted_closing_price,
                        opening_price=decrypted_opening_price,
                        highest_price=decrypted_highest_price,
                        lowest_price=decrypted_lowest_price,
                        volume=decrypted_volume
                    )

                    decrypted_stockdata_list.append(decrypted_stock_data)
                return decrypted_stockdata_list

            if self.client_type == EClientType.CENTRALIZED_ML:
                # Centralized ML client
                decrypted_all_stocks = {ticker: decrypt_stock_data(stock_data) for ticker, stock_data in
                                        received_data['all_stocks'].items()}
                decrypted_global_evaluation_dataset = {ticker: decrypt_stock_data(stock_data) for ticker, stock_data in
                                                       received_data['global_evaluation_dataset'].items()}

                logger.debug(
                    "Received centralized ML data for client [%s; %s]: count_all_stocks=%d, count_global_evaluation_dataset=%d",
                    self.client_id, self.client_type, len(decrypted_all_stocks),
                    len(decrypted_global_evaluation_dataset)
                )

                return decrypted_all_stocks, decrypted_global_evaluation_dataset

            else:
                # Federated Learning client
                decrypted_ticker_data = {ticker: decrypt_stock_data(stock_data) for ticker, stock_data in
                                         received_data['stock_data'].items()}

                if len(decrypted_ticker_data) == 0:
                    logger.error("Received training data for client [%s] is empty!", self.client_id)
                else:
                    for ticker, stockdata in decrypted_ticker_data.items():
                        stockdata_amount = len(stockdata)
                        first_date = stockdata[0].date
                        last_date = stockdata[stockdata_amount - 1].date

                        logger.debug(
                            "Received training data for client [%s; %s]: {%s}: count=%d, first_date=%s, last_date=%s",
                            self.client_id, self.client_type, ticker, stockdata_amount, first_date, last_date)

                return decrypted_ticker_data

        except requests.exceptions.HTTPError as http_err:
            logger.error("HTTP error occurred while getting training data from server for Client [%s, %s]: %s",
                         self.client_id, self.client_type, str(http_err))
            raise ClientRegistrationException(
                f"HTTP error occurred while getting training data from server for Client [{self.client_id}, {self.client_type}]: {str(http_err)}")
        except requests.RequestException as e:
            logger.error("Request failed while getting training data from server for Client [%s, %s]: %s",
                         self.client_id, self.client_type, str(e))
            raise ClientRegistrationException(
                f"Request failed while getting training data from server for Client [{self.client_id}, {self.client_type}]: {str(e)}")


    def wait_for_training_data_ready(self, hostname: str, port: int):
        url = f"{hostname}{port}/training-data/status"
        while True:
            try:
                response = requests.get(url)
                response.raise_for_status()
                if response.json().get("status"):
                    break
            except requests.RequestException as e:
                logger.error("Error occured while waiting for training data from server, Client[%s, %s]: %s",
                             self.client_id, self.client_type, str(e))
                pass
            time.sleep(1)

    def set_client_id(self, client_id):
        self.client_id = client_id

    @abstractmethod
    def process_received_data(self):
        pass
