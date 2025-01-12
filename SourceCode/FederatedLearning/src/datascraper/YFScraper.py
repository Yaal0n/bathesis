from typing import List

from yahoofinancials import YahooFinancials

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
                # Skip if any attribute is None
                if None in attribute.values():
                    logger.debug("Skipping attribute due to None value: %s", attribute)
                    continue

                logger.debug("Processing attribute: %s", attribute)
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
            logger.debug("Fetching data for Ticker [%s]: Data amount: %s, First date: %s, Last date: %s", ticker, len(total_stock_data[ticker]), total_stock_data[ticker][0].date,
                         total_stock_data[ticker][len(total_stock_data[ticker])-1].date)
        return total_stock_data

    # def scrape_stock_data(self) -> dict[str, List[StockData]]:
    #     """
    #     Scrapes historical stock data for the tickers specified in the configuration.
    #
    #
    #     Returns:
    #         dict[str, List[StockData]]: A dictionary where keys are tickers, and values are lists of StockData objects.
    #     """
    #     total_stock_data = {}
    #     for ticker in self.tickers:
    #         logger.info(f"Fetching data for {ticker}")
    #         stock_data_list = self._fetch_ticker_data(ticker)
    #         if stock_data_list:
    #             total_stock_data[ticker] = stock_data_list
    #             logger.debug(f"Fetched {len(stock_data_list)} records for {ticker}")
    #     return total_stock_data
    #
    # def _fetch_ticker_data(self, ticker: str) -> List[StockData]:
    #     """
    #     Fetches and processes stock data for a single ticker.
    #
    #     Uses the YahooFinancials library to fetch historical stock data for a ticker between the configured start and end dates.
    #
    #     Args:
    #         ticker (str): The ticker symbol.
    #
    #     Returns:
    #         List[StockData]: A list of processed StockData objects.
    #     """
    #     yahoo_financials = YahooFinancials(ticker)
    #     stock_data_json = yahoo_financials.get_historical_price_data(
    #         self.begin_date, self.end_date, self.observation_interval
    #     )
    #     #prices_attributes = stock_data_json.get(ticker, {}).get('prices', [])
    #     prices_attributes = stock_data_json[ticker]['prices']
    #
    #     stock_data_list = []
    #     for attribute in prices_attributes:
    #         if None in attribute.values():
    #             logger.debug(f"Skipping invalid data for {ticker}: {attribute}")
    #             continue
    #
    #         stock_data = StockData(
    #             date=attribute['formatted_date'],
    #             closing_price=attribute['close'],
    #             opening_price=attribute['open'],
    #             highest_price=attribute['high'],
    #             lowest_price=attribute['low'],
    #             volume=attribute['volume'],
    #         )
    #         stock_data_list.append(stock_data)
    #
    #     return stock_data_list
