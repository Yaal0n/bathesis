# stockdata_distributor/DistributionServerDataManager.py
from typing import Dict, List
import uuid

from src.communication_helper.CommunicationDataModels import StockData
from src.communication_helper.EClientType import EClientType

import logging
import src.logging_config
from src.exceptions.StockDataInsertionException import StockDataInsertionException
from src.exceptions.ClientRegistrationException import ClientRegistrationException
src.logging_config.setup_logging()
logger = logging.getLogger('DistributionServerDataManager')


class DistributionServerDataManager:
    def __init__(self):
        self.clients: Dict[str, EClientType] = {}
        self.all_stocks: Dict[str, List[StockData]] = {}

    def insert_stock_data_for_ticker(self, ticker: str, stock_data: List[StockData]):
        self.all_stocks[ticker] = stock_data

        for stock_ticker in self.all_stocks.keys():
            logger.debug("Distribution Server Data after Insertion of Ticker %s: %s", stock_ticker,
                         str(self.all_stocks[stock_ticker]))

        if self.all_stocks.get(ticker) != stock_data:
            raise StockDataInsertionException(f"Failed to insert stock data for ticker {ticker}")

    def register_client(self, client_type: EClientType) -> str:
        client_id = str(uuid.uuid4())
        self.clients[client_id] = client_type

        if client_id not in self.clients:
            raise ClientRegistrationException(f"Failed to register client {client_id}")

        return client_id

    def get_stock_data_for_client(self, client_id: str) -> Dict[str, bytes]:
        if client_id not in self.clients:
            raise ValueError("Client not found")

        return {ticker: self.all_stocks[ticker] for ticker in self.clients[client_id] if ticker in self.stock_data}

    def add_ticker_to_client(self, client_id: str, ticker: str):
        if client_id not in self.clients:
            raise ValueError("Client not found")

        if ticker not in self.clients[client_id]:
            self.clients[client_id].append(ticker)
