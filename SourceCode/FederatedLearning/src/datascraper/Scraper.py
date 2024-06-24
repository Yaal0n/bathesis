from abc import ABC, abstractmethod
from typing import List
from src.datahelper import StockData
import configparser
import os
import logging
import src.logging_config
from src.datahelper.DataSender import DataSender
from src.exceptions.InvalidStartConifgurationException import InvalidStartConfigurationException

src.logging_config.setup_logging()
logger = logging.getLogger('Scraper')


class Scraper(ABC):
    """
    Abstract base class for scraping stock data and sending it to a distribution server.

    Attributes:
        config_parser (ConfigParser): Configuration parser for reading the start configuration file.
        configuration_name (str): The name of the start configuration file.
        tickers (List[str]): List of stock tickers to scrape.
        encryption_key (str): Encryption key for securing communication data.
        begin_date (str): Start date for the stock data timeframe.
        end_date (str): End date for the stock data timeframe.
        observation_interval (str): Interval for observing stock data.
        distribution_server_host_name (str): Hostname of the distribution server.
        distribution_server_port (str): Port of the distribution server.
    """
    def __init__(self):
        """
        Initializes the Scraper with the start configuration settings.

        Loads the configuration file and sets up attributes based on the start configuration.
        """
        self.config_parser = configparser.ConfigParser()
        self.configuration_name = 'startConfig.ini'
        self._load_configuration()
        self.tickers = self._get_tickers()
        self.encryption_key = self._get_encryption_key()
        self.begin_date = None
        self.end_date = None
        self._set_stock_data_timeframe()
        self.observation_interval = self._get_stock_data_observation_interval()
        self.distribution_server_host_name = None
        self.distribution_server_port = None
        self._set_server_connection_details()

    @abstractmethod
    def scrape_stock_data(self) -> dict[str, List[StockData]]:
        """
        Abstract method to scrape stock data.

        Returns:
            dict[str, List[StockData]]: A dictionary with tickers as keys and lists of StockData as values.
        """
        pass

    def send_stock_data_to_distribution_server(self, total_stock_data: dict[str, List[StockData]]):
        """
        Sends the scraped stock data to the distribution server.

        Args:
            total_stock_data (dict[str, List[StockData]]): A dictionary with tickers as keys and lists of StockData as values.
        """
        data_sender = DataSender(self.distribution_server_host_name, self.distribution_server_port, self.encryption_key)

        data_sender.send_to_distribution_server(total_stock_data)

    def _load_configuration(self):
        """
        Loads the start configuration file.

        Raises:
            FileNotFoundError: If the start configuration file does not exist.
        """
        config_path = os.path.join(os.path.dirname(__file__), '..', self.configuration_name)

        if not os.path.exists(config_path):
            logger.error("Start configuration file not found!")
            raise FileNotFoundError(f"The configuration file {self.configuration_name} does not exist.")

        self.config_parser.read(config_path)

    def _get_tickers(self) -> List[str]:
        """
        Retrieves the list of stock tickers from the start configuration.

        Returns:
            List[str]: A list of stock tickers.

        Raises:
            InvalidStartConfigurationException: If no tickers are found in the start configuration.
        """
        tickers = self.config_parser.get('Tickers', 'tickers').split(', ')

        if not any(ticker.strip() for ticker in tickers):
            logger.error("Tickers not found in start configuration!")
            raise InvalidStartConfigurationException("Tickers not found in start configuration!")

        return tickers

    def _get_encryption_key(self) -> str:
        """
        Retrieves the encryption key from the start configuration.

        Returns:
            str: The encryption key.

        Raises:
            InvalidStartConfigurationException: If the encryption key is not found in the start configuration.
        """
        encryption_key = self.config_parser.get('DistributionServerDetails', 'distribution_key')

        if not encryption_key:
            logger.error("Encryption key for data distribution server not found in start configuration!")
            raise InvalidStartConfigurationException(
                "Encryption key for data distribution server not found in start configuration!")

        return encryption_key

    def _set_stock_data_timeframe(self):
        """
        Sets the stock data timeframe (begin date and end date) based on the start configuration.

        Raises:
            InvalidStartConfigurationException: If the begin date or end date is not found in the start configuration.
        """
        self.begin_date = self.config_parser.get('StockTimeFrame', 'begin_date')
        self.end_date = self.config_parser.get('StockTimeFrame', 'end_date')

        if not self.begin_date or not self.end_date:
            logger.error("Begin and end date not found in start configuration!")
            raise InvalidStartConfigurationException("Begin and end date not found in start configuration!")

    def _get_stock_data_observation_interval(self):
        """
        Retrieves the stock data observation interval from the start configuration.

        Returns:
            str: The observation interval.

        Raises:
            InvalidStartConfigurationException: If the observation interval is not found in the start configuration.
        """
        observation_interval = self.config_parser.get('StockTimeFrame', 'observation_interval')

        if not observation_interval:
            logger.error("Observation interval not found in start configuration!")
            raise InvalidStartConfigurationException("Observation interval not found in start configuration!")

        return observation_interval

    def _set_server_connection_details(self):
        """
         Sets the distribution server connection details (hostname and port) from the start configuration.

         Raises:
             InvalidStartConfigurationException: If the distribution server connection details are not found in the start configuration.
         """
        self.distribution_server_host_name = self.config_parser.get('DistributionServerDetails', 'host')
        self.distribution_server_port = self.config_parser.get('DistributionServerDetails', 'port')

        if not self.distribution_server_host_name or not self.distribution_server_port:
            logger.error("Server connection details not found in start configuration!")
            raise InvalidStartConfigurationException("Server connection details not found in start configuration!")
