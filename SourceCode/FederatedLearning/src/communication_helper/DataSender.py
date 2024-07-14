from typing import List, Dict
import logging
import src.logging_config
import requests
from src.communication_helper.DataEncryptor import Encryptor
from src.communication_helper.CommunicationDataModels import StockData, TickerData, EncryptedStockData
from src.exceptions.StockDataInsertionException import StockDataInsertionException

src.logging_config.setup_logging()
logger = logging.getLogger('DataSender')


class DataSender:
    """
    A class for sending encrypted stock data to a distribution server.

    Attributes:
        hostname (str): The hostname of the distribution server.
        port (int): The port of the distribution server.
        encryptor (Encryptor): An instance of the Encryptor class initialized with the provided encryption key.
    """

    def __init__(self, hostname: str, port: int, encryption_key: str):
        """
        Initializes the DataSender with the specified hostname, port, and encryption key.

        Args:
            hostname (str): The hostname of the distribution server.
            port (int): The port of the distribution server.
            encryption_key (str): The encryption key used to initialize the Encryptor.
        """
        self.hostname = hostname
        self.port = port
        self.encryptor = Encryptor(encryption_key)
        logger.info("DataSender initialized with hostname %s and port %s", hostname, port)

    # def send_to_distribution_server(self, total_stock_data: dict[str, List[StockData]]):
    #     """
    #     Encrypst stock data and sends it to the distribution server for each ticker.
    #
    #     Args:
    #         total_stock_data (dict[str, List[StockData]]): A dictionary where the keys are ticker symbols
    #                                                        and the values are lists of StockData objects.
    #
    #     Raises:
    #         StockDataInsertionException: If the data insertion fails for any ticker.
    #     """
    #     for ticker in total_stock_data:
    #         logger.debug("Stockdata for ticker %s: %s", ticker, total_stock_data[ticker])
    #         encrypted_stock_data = []
    #
    #         for price_data in total_stock_data[ticker]:
    #             price_data_json = price_data.json()
    #             encrypted_price_data = self.encryptor.encrypt(price_data_json.encode())
    #             encrypted_stock_data.append(encrypted_price_data.decode())
    #
    #         logger.debug("Encrypted stock data for ticker %s: %s", ticker, str(encrypted_stock_data))
    #
    #         response = requests.post(
    #             f"{self.hostname}{self.port}/{ticker}/insertData",
    #             json=encrypted_stock_data
    #         )
    #
    #         if response.status_code == 201:
    #             logger.info("Stock data sent successfully for ticker %s. Response: %s", ticker, response.text)
    #         else:
    #             logger.error("Failed to insert data for ticker %s. Status code: %s, Response: %s", ticker,
    #                          response.status_code, response.text)
    #             raise StockDataInsertionException(
    #                 f"Failed to insert data for ticker {ticker}. Response: {response.text}")

    def send_to_distribution_server(self, total_stock_data: Dict[str, List[StockData]]):
        """
        Encrypts stock data and sends it to the distribution server for each ticker.

        Args:
            total_stock_data (Dict[str, List[StockData]]): A dictionary where the keys are ticker symbols
                                                           and the values are lists of StockData objects.

        Raises:
            StockDataInsertionException: If the data insertion fails for any ticker.
        """
        encrypted_data = {}

        for ticker, stock_data_list in total_stock_data.items():
            logger.debug("Stockdata for ticker %s: %s", ticker, stock_data_list)
            encrypted_stock_data = []

            for price_data in stock_data_list:
                encrypted_date = self.encryptor.encrypt(price_data.date)
                encrypted_closing_price = self.encryptor.encrypt(str(price_data.closing_price))
                encrypted_opening_price = self.encryptor.encrypt(str(price_data.opening_price))

                encrypted_stock_data.append(
                    EncryptedStockData(
                        encrypted_date=encrypted_date,
                        encrypted_closing_price=encrypted_closing_price,
                        encrypted_opening_price=encrypted_opening_price
                    )
                )

            logger.debug("Encrypted stock data for ticker %s: %s", ticker, encrypted_stock_data)
            encrypted_data[ticker] = encrypted_stock_data

        ticker_data = TickerData(stock_data=encrypted_data)
        response = requests.post(
            f"{self.hostname}{self.port}/insertData",
            json=ticker_data.dict()
        )

        if response.status_code == 201:
            logger.info("Stock data sent successfully. Response: %s", response.text)
        else:
            logger.error("Failed to insert data. Status code: %s, Response: %s",
                         response.status_code, response.text)
            raise StockDataInsertionException(
                f"Failed to insert data. Response: {response.text}")
