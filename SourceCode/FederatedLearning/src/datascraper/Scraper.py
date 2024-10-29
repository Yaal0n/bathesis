from abc import ABC, abstractmethod
from typing import List
from src.communication_helper import CommunicationDataModels
import configparser
import os
import logging
import src.logging_config
from src.communication_helper.CommunicationDataModels import StockData
from src.communication_helper.DataSender import DataSender
from src.environment_configuration.ScraperConfigurationParser import ScraperConfigurationParser
from src.exceptions.InvalidStartConifgurationException import InvalidStartConfigurationException

src.logging_config.setup_logging()
logger = logging.getLogger('Scraper')


class Scraper(ABC):
    """
    Abstract base class for scraping stock data and sending it to a distribution server.

    Attributes:
        config_parser (ScraperConfigurationParser): Configuration parser for reading the scraper parameters from the start configuration file.
        tickers (List[str]): List of stock tickers to scrape.
        encryption_key (str): Scraper-specific encryption key for securing communication data.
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
        self.config_parser = ScraperConfigurationParser()
        self.tickers = self.config_parser.get_tickers()
        self.encryption_key = self.config_parser.get_encryption_key()
        self.begin_date = self.config_parser.get_stock_data_begin_date()
        self.end_date = self.config_parser.get_stock_data_end_date()
        self.observation_interval = self.config_parser.get_stock_data_observation_frequency()
        self.distribution_server_host_name = self.config_parser.get_distribution_server_host_name()
        self.distribution_server_port = self.config_parser.get_distribution_server_port()

    @abstractmethod
    def scrape_stock_data(self) -> dict[str, List[StockData]]:
        """
        Abstract method to scrape stock data.

        Returns:
            dict[str, List[CommunicationDataModels]]: ®A dictionary with tickers as keys and lists of StockData as values.
        """
        pass

    def send_stock_data_to_distribution_server(self, total_stock_data: dict[str, List[StockData]]):
        """
        Sends the scraped stock data to the distribution server.

        Args:
            total_stock_data (dict[str, List[CommunicationDataModels]]): A dictionary with tickers as keys and lists of StockData as values.
        """
        data_sender = DataSender(self.distribution_server_host_name, self.distribution_server_port, self.encryption_key)

        data_sender.send_to_distribution_server(total_stock_data)
