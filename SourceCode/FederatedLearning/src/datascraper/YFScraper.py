from typing import List

from yahoofinancials import YahooFinancials

from src.datahelper.DataSender import DataSender
from src.datahelper.StockData import StockData
from src.datascraper.Scraper import Scraper


class YFScraper(Scraper):
    def scrape_stock_data(self) -> dict[str, List[StockData]]:
        total_stock_data: dict[str, List[StockData]] = {}
        for ticker in self.tickers:
            print(f"Fetching data for {ticker}")
            yahoo_financials = YahooFinancials(ticker)
            begin_date = self.config_parser.get('StockTimeFrame', 'begin_date')
            end_date = self.config_parser.get('StockTimeFrame', 'end_date')
            observation_interval = self.config_parser.get('StockTimeFrame', 'observation_interval')

            stock_data_json = yahoo_financials.get_historical_price_data(begin_date, end_date, observation_interval)

            prices_attributes = stock_data_json[ticker]['prices']
            print(f"Extracted prices data for {ticker}: {prices_attributes}")

            stock_data_list = []

            for attribute in prices_attributes:
                stock_data = StockData(
                    date=attribute['formatted_date'],
                    closing_price=attribute['close'],
                    opening_price=attribute['open']
                )
                stock_data_list.append(stock_data)
                print(f"Created StockData object for {ticker} on {attribute['formatted_date']}: {stock_data}")

            total_stock_data[ticker] = stock_data_list
        return total_stock_data

    def send_stock_data_to_distribution_server(self, total_stock_data: dict[str, List[StockData]]):
        distribution_server_host_name = self.config_parser.get('DistributionServerDetails', 'host')
        distribution_server_port = self.config_parser.get('DistributionServerDetails', 'port')
        data_sender = DataSender(distribution_server_host_name, distribution_server_port, self.encryption_key)

        data_sender.send_to_distribution_server(total_stock_data)