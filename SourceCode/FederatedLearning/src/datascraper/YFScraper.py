from typing import List

from yahoofinancials import YahooFinancials
import src
from src.communication_helper.CommunicationDataModels import StockData
from src.datascraper.Scraper import Scraper
import logging
import src.logging_config

src.logging_config.setup_logging()
logger = logging.getLogger('YFScraper')


class YFScraper(Scraper):
    """
    A class that scrapes stock data using the YahooFinancials library and the configuration provided by the Scraper base class.

    Inherits from:
        Scraper: The abstract base class that provides configuration and methods for scraping stock data.

    Methods:
        scrape_stock_data() -> dict[str, List[StockData]]:
            Scrapes stock data for the tickers specified in the configuration and returns it as a dictionary.
    """
    def scrape_stock_data(self) -> dict[str, List[StockData]]:
        """
        Scrapes historical stock data for the tickers specified in the configuration.

        Uses the YahooFinancials library to fetch historical stock data for each ticker between the configured start and end dates.

        Returns:
            dict[str, List[StockData]]: A dictionary where the keys are ticker symbols and the values are lists of StockData objects.
        """
        total_stock_data: dict[str, List[StockData]] = {}
        for ticker in self.tickers:
            logger.info(f"Fetching data for {ticker}")
            yahoo_financials = YahooFinancials(ticker)

            stock_data_json = yahoo_financials.get_historical_price_data(self.begin_date, self.end_date,
                                                                         self.observation_interval)

            prices_attributes = stock_data_json[ticker]['prices']

            logger.debug("Extracted prices data for %s: %s", ticker, prices_attributes)

            stock_data_list = []

            for attribute in prices_attributes:
                stock_data = StockData(
                    date=attribute['formatted_date'],
                    closing_price=attribute['close'],
                    opening_price=attribute['open'],
                    highest_price=attribute['high'],
                    lowest_price=attribute['low'],
                    volume=attribute['volume'],

                )
                stock_data_list.append(stock_data)
                logger.debug("Created StockData object for %s on %s: %s", ticker, attribute['formatted_date'],
                             str(stock_data))

            total_stock_data[ticker] = stock_data_list
        return total_stock_data

