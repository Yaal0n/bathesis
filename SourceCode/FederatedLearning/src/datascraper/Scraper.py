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
    def __init__(self):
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
        pass

    def send_stock_data_to_distribution_server(self, total_stock_data: dict[str, List[StockData]]):
        data_sender = DataSender(self.distribution_server_host_name, self.distribution_server_port, self.encryption_key)

        data_sender.send_to_distribution_server(total_stock_data)

    def _load_configuration(self):
        config_path = os.path.join(os.path.dirname(__file__), '..', self.configuration_name)

        if not os.path.exists(config_path):
            logger.error("Start configuration file not found!")
            raise FileNotFoundError(f"The configuration file {self.configuration_name} does not exist.")

        self.config_parser.read(config_path)

    def _get_tickers(self) -> List[str]:
        tickers = self.config_parser.get('Tickers', 'tickers').split(', ')

        if not any(ticker.strip() for ticker in tickers):
            logger.error("Tickers not found in start configuration!")
            raise InvalidStartConfigurationException("Tickers not found in start configuration!")

        return tickers

    def _get_encryption_key(self) -> str:
        encryption_key = self.config_parser.get('DistributionServerDetails', 'distribution_key')

        if not encryption_key:
            logger.error("Encryption key for data distribution server not found in start configuration!")
            raise InvalidStartConfigurationException(
                "Encryption key for data distribution server not found in start configuration!")

        return encryption_key

    def _set_stock_data_timeframe(self):
        self.begin_date = self.config_parser.get('StockTimeFrame', 'begin_date')
        self.end_date = self.config_parser.get('StockTimeFrame', 'end_date')

        if not self.begin_date or not self.end_date:
            logger.error("Begin and end date not found in start configuration!")
            raise InvalidStartConfigurationException("Begin and end date not found in start configuration!")

    def _get_stock_data_observation_interval(self):
        observation_interval = self.config_parser.get('StockTimeFrame', 'observation_interval')

        if not observation_interval:
            logger.error("Observation interval not found in start configuration!")
            raise InvalidStartConfigurationException("Observation interval not found in start configuration!")

        return observation_interval

    def _set_server_connection_details(self):
        self.distribution_server_host_name = self.config_parser.get('DistributionServerDetails', 'host')
        self.distribution_server_port = self.config_parser.get('DistributionServerDetails', 'port')

        if not self.distribution_server_host_name or not self.distribution_server_port:
            logger.error("Server connection details not found in start configuration!")
            raise InvalidStartConfigurationException("Server connection details not found in start configuration!")
