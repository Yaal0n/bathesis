from abc import ABC, abstractmethod
from typing import List
from src.datahelper import StockData
import configparser
import os


class Scraper(ABC):
    def __init__(self):
        self.config_parser = configparser.ConfigParser()
        self.configuration_name = 'startConfig.ini'
        self._load_configuration()
        self.tickers = self._get_tickers()
        self.encryption_key = self._get_encryption_key()

    @abstractmethod
    def scrape_stock_data(self) -> dict[str, List[StockData]]:
        pass

    @abstractmethod
    def send_stock_data_to_distribution_server(self, stock_data: dict[str, List[StockData]]):
        pass

    def _load_configuration(self):
        config_path = os.path.join(os.path.dirname(__file__), '..', self.configuration_name)
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"The configuration file {self.configuration_name} does not exist.")
        self.config_parser.read(config_path)

    def _get_tickers(self) -> List[str]:
        tickers = self.config_parser.get('Tickers', 'tickers').split(',')
        return tickers

    def _get_encryption_key(self) -> str:
        encryption_key = self.config_parser.get('DistributionServerDetails', 'distribution_key')
        return encryption_key
