# stockdata_distributor/DistributionServerDataManager.py
import random
from math import ceil
from typing import Dict, List
import uuid

from src.communication_helper.CommunicationDataModels import StockData, TickerData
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
        self.client_encryption_keys: Dict[str, str] = {}
        self.all_stocks: Dict[str, List[StockData]] = {}
        self.client_to_data_mapping: Dict[str, Dict[str, List[StockData]]] = {}

    def insert_stock_data_for_ticker(self, ticker: str, stock_data: List[StockData]):
        self.all_stocks[ticker] = stock_data

        for stock_ticker in self.all_stocks.keys():
            logger.debug("Distribution Server Data after Insertion of Ticker %s: %s", stock_ticker,
                         str(self.all_stocks[stock_ticker]))

        if self.all_stocks.get(ticker) != stock_data:
            raise StockDataInsertionException(f"Failed to insert stock data for ticker {ticker}")

    def register_client(self, client_type: EClientType, client_encryption_key: str) -> str:
        client_id = str(uuid.uuid4())
        self.clients[client_id] = client_type
        self.client_encryption_keys[client_id] = client_encryption_key

        if client_id not in self.clients:
            raise ClientRegistrationException(f"Failed to register client {client_id}")

        self.client_to_data_mapping = {client_id: {} for client_id in self.clients.keys()}

        return client_id

    def get_ticker_data_for_client(self, client_id: str) -> Dict[
        str, List[StockData]]:  #TODO add throws custom exception
        if client_id not in self.clients:
            raise ValueError("Client not found")  #ClientNotFoundException

        client_type = self.clients[client_id]

        if client_type == EClientType.CENTRALIZED_ML:
            return self.all_stocks
        elif client_type == EClientType.FEDERATED_LEARNING:
            #self._initialize_client_to_data_mapping()

            if len(self.client_to_data_mapping) == 0:
                logger.error("While getting training data for client [%s]: training data is empty!", client_id)

            for ticker, stockdata in self.client_to_data_mapping.items():
                logger.debug("Training data parted for client [%s]: %s", client_id, stockdata)

            return self.client_to_data_mapping[client_id]

    def initialize_client_to_data_mapping(self):
        amount_tickers = len(self.all_stocks)
        amount_clients = len(self.clients)
        client_ids = list(self.clients.keys())

        if amount_tickers == amount_clients:
            tickers = list(self.all_stocks.keys())

            for i in range(amount_tickers):
                self.client_to_data_mapping[client_ids[i]][tickers[i]] = self.all_stocks[tickers[i]]
            # Distribute tickers to clients using round-robin
            # for ticker_index, ticker in enumerate(tickers):
            #     client_id = client_ids[ticker_index % len(client_ids)]
            #     self.client_to_data_mapping[client_id][ticker] = self.all_stocks[ticker]
        else:
            client_index = 0
            for ticker, stock_data_list in self.all_stocks.items():
                total_stock_data = len(stock_data_list)

                if total_stock_data == 0:  #TODO exception that all stocks is empty
                    continue

                chunk_size = ceil(
                    total_stock_data / amount_clients)  #ceil rounds up to nearest integer, so uneven datasets get correctly split

                for i in range(0, total_stock_data, chunk_size):
                    data_chunk = stock_data_list[i:i + chunk_size]
                    client_id = client_ids[client_index]

                    if ticker not in self.client_to_data_mapping[client_id]:
                        self.client_to_data_mapping[client_id][ticker] = []

                    self.client_to_data_mapping[client_id][ticker].extend(data_chunk)
                    client_index = (client_index + 1) % amount_clients

    # def _get_fraction_of_data(self, client_id: str, total_clients: int) -> Dict[str, List[StockData]]: #TODO throw custom exception if dataset is too small for amount of FL clients
    #     amount_tickers = len(self.all_stocks)
    #     amount_clients = len(self.clients)
    #
    #
    #
    #     if amount_tickers == amount_clients:
    #
    #     else:
    #
    #
    #
    #     sampled_data = {}
    #     for ticker, data in self.all_stocks.items():
    #         sample_size = len(data) // total_clients
    #         random.seed(client_id)  # Ensure different clients get different data partitions
    #         sampled_data[ticker] = random.sample(data, sample_size)
    #     return sampled_data

    def add_ticker_to_client(self, client_id: str, ticker: str):
        if client_id not in self.clients:
            raise ValueError("Client not found")

        if ticker not in self.clients[client_id]:
            self.clients[client_id].append(ticker)
