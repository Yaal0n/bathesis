import logging
from datetime import datetime
from typing import List

import src
from src.environment_configuration.StartConfigurationParser import StartConfigurationParser
from src.exceptions.InvalidStartConifgurationException import InvalidStartConfigurationException

src.logging_config.setup_logging()
logger = logging.getLogger('ScraperConfigurationParser')


class ScraperConfigurationParser(StartConfigurationParser):

    def get_encryption_key(self) -> str:
        """
        Retrieves the scraper-specific encryption key from the start configuration.

        Returns:
            str: The encryption key.

        Raises:
            InvalidStartConfigurationException: If the encryption key is not found in the start configuration.
        """
        encryption_key = self.config_parser.get('DistributionServerDetails', 'scraper_distribution_key')

        if not encryption_key:
            logger.error("Encryption key for data distribution server not found in start configuration!")
            raise InvalidStartConfigurationException(
                "Encryption key for data distribution server not found in start configuration!")

        return encryption_key

    def get_tickers(self) -> List[str]:
        """
        Retrieves the list of stock tickers to scrape from the start configuration.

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

    def get_stock_data_begin_date(self) -> datetime:
        """
        Gets the begin_date parameter for scraping based on the start configuration.

        Raises:
            InvalidStartConfigurationException: If the begin date is not found in the start configuration.
        """
        begin_date = self.config_parser.get('StockTimeFrame', 'begin_date')

        if not begin_date:
            logger.error("Begin date not found in start configuration!")
            raise InvalidStartConfigurationException("Begin date not found in start configuration!")

        return begin_date

    def get_stock_data_end_date(self) -> datetime:
        """
        Gets the end_date parameter for scraping based on the start configuration.

        Raises:
            InvalidStartConfigurationException: If the end date is not found in the start configuration.
        """
        end_date = self.config_parser.get('StockTimeFrame', 'end_date')

        if not end_date:
            logger.error("End date not found in start configuration!")
            raise InvalidStartConfigurationException("End date not found in start configuration!")

        return end_date

    def get_stock_data_observation_interval(self):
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
