# stockdata_distributor/DistributionServerDataManager.py
import random
from math import ceil
from typing import Dict, List, Union, Tuple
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
        self.global_evaluation_dataset: Dict[str, List[StockData]] = {}

    def insert_stock_data_for_ticker(self, ticker: str, stock_data: List[StockData]):
        self.all_stocks[ticker] = stock_data

        # for stock_ticker in self.all_stocks.keys():
        #     logger.debug("Distribution Server Data after Insertion of Ticker %s: %s", stock_ticker,
        #                  str(self.all_stocks[stock_ticker]))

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

    # def get_ticker_data_for_client(self, client_id: str) -> Dict[
    #     str, List[StockData]]:  #TODO add throws custom exception
    #     if client_id not in self.clients:
    #         raise ValueError("Client not found")  #ClientNotFoundException
    #
    #     client_type = self.clients[client_id]
    #
    #     if client_type == EClientType.CENTRALIZED_ML:
    #         return self.all_stocks, self.global_evaluation_dataset
    #     elif client_type == EClientType.FEDERATED_LEARNING:
    #
    #         if len(self.client_to_data_mapping) == 0:
    #             logger.error("While getting training data for client [%s]: training data is empty!", client_id)
    #
    #         # for ticker, stockdata in self.client_to_data_mapping.items():
    #         #     logger.debug("Training data parted for client [%s]: %s", client_id, stockdata)
    #
    #         return self.client_to_data_mapping[client_id]

    def get_ticker_data_for_client(self, client_id: str) -> Union[
        Dict[str, List[StockData]], Tuple[Dict[str, List[StockData]], Dict[str, List[StockData]]]]:
        if client_id not in self.clients:
            raise Exception("Client not found")

        client_type = self.clients[client_id]

        if client_type == EClientType.CENTRALIZED_ML:
            return self.all_stocks, self.global_evaluation_dataset
        elif client_type == EClientType.FEDERATED_LEARNING:
            if len(self.client_to_data_mapping) == 0:
                logger.error("While getting training data for client [%s]: training data is empty!", client_id)

            return self.client_to_data_mapping[client_id]

        raise Exception("Unsupported client type")

    # def initialize_client_to_data_mapping(self):
    #     logger.debug("Initializing client to data mapping")
    #     amount_tickers = len(self.all_stocks)
    #     amount_clients = len(self.clients)
    #     client_ids = list(self.clients.keys())
    #
    #     if amount_tickers != 2:
    #         raise ValueError("The number of tickers should always be 2.")
    #
    #     if amount_clients < 2:
    #         raise ValueError("The number of clients should be at least 2.")
    #
    #     tickers = list(self.all_stocks.keys())
    #     half_clients = amount_clients // 2
    #
    #     # Split data into training and testing sets (80% training, 20% testing)
    #     for ticker in tickers:
    #         data = self.all_stocks[ticker]
    #         split_index = int(len(data) * 0.8)
    #         training_data = data[:split_index]
    #         testing_data = data[split_index:]
    #
    #         self.all_stocks[ticker] = training_data
    #         self.global_evaluation_dataset[ticker] = testing_data
    #
    #     # Split clients into two halves
    #     first_half_clients = client_ids[:half_clients]
    #     second_half_clients = client_ids[half_clients:]
    #
    #     # Distribute training data for the first ticker to the first half of the clients
    #     total_first_ticker_data = len(self.all_stocks[tickers[0]])
    #     base_chunk_size_first_ticker = total_first_ticker_data // len(first_half_clients)
    #     remainder_first_ticker = total_first_ticker_data % len(first_half_clients)
    #
    #     current_index = 0
    #     for i, client_id in enumerate(first_half_clients):
    #         extra = 1 if i < remainder_first_ticker else 0
    #         chunk_size = base_chunk_size_first_ticker + extra
    #         self.client_to_data_mapping[client_id][tickers[0]] = self.all_stocks[tickers[0]][
    #                                                              current_index:current_index + chunk_size]
    #         current_index += chunk_size
    #
    #     # Distribute training data for the second ticker to the second half of the clients
    #     total_second_ticker_data = len(self.all_stocks[tickers[1]])
    #     base_chunk_size_second_ticker = total_second_ticker_data // len(second_half_clients)
    #     remainder_second_ticker = total_second_ticker_data % len(second_half_clients)
    #
    #     current_index = 0
    #     for i, client_id in enumerate(second_half_clients):
    #         extra = 1 if i < remainder_second_ticker else 0
    #         chunk_size = base_chunk_size_second_ticker + extra
    #         self.client_to_data_mapping[client_id][tickers[1]] = self.all_stocks[tickers[1]][
    #                                                              current_index:current_index + chunk_size]
    #         current_index += chunk_size

    def initialize_client_to_data_mapping(self):
        logger.debug("Initializing client to data mapping")
        self._validate_input_data()

        tickers = list(self.all_stocks.keys())
        half_clients = len(self.clients) // 2

        self._split_data_into_training_and_testing(tickers)
        self._distribute_data_to_clients(tickers[0], list(self.clients.keys())[:half_clients])
        self._distribute_data_to_clients(tickers[1], list(self.clients.keys())[half_clients:])

    def _validate_input_data(self):
        if len(self.all_stocks) != 2:
            raise ValueError("The number of tickers should always be 2.")

        if len(self.clients) < 2:
            raise ValueError("The number of clients should be at least 2.")

    def _split_data_into_training_and_testing(self, tickers):
        for ticker in tickers:
            data = self.all_stocks[ticker]
            split_index = int(len(data) * 0.8)
            self.all_stocks[ticker] = data[:split_index]
            self.global_evaluation_dataset[ticker] = data[split_index:]

    def _distribute_data_to_clients(self, ticker, client_ids):
        total_data = len(self.all_stocks[ticker])
        base_chunk_size = total_data // len(client_ids)
        remainder = total_data % len(client_ids)

        current_index = 0
        for i, client_id in enumerate(client_ids):
            extra = 1 if i < remainder else 0
            chunk_size = base_chunk_size + extra
            self.client_to_data_mapping[client_id][ticker] = self.all_stocks[ticker][
                                                             current_index:current_index + chunk_size]
            current_index += chunk_size

    def add_ticker_to_client(self, client_id: str, ticker: str):
        if client_id not in self.clients:
            raise ValueError("Client not found")

        if ticker not in self.clients[client_id]:
            self.clients[client_id].append(ticker)
