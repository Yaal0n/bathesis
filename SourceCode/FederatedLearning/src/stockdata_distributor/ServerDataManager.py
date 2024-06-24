# stockdata_distributor/ServerDataManager.py
from typing import Dict, List
import uuid
from src.datahelper import StockData
from src.exceptions import StockDataInsertionException

# Pydantic models


class DataManager:
    def __init__(self):
        # self.clients: Dict[str, List[str]] = {}
        self.all_stocks: Dict[str, List[StockData]] = {}

    def insert_stock_data_for_ticker(self, ticker: str, stock_data: StockData):
        self.all_stocks[ticker] = stock_data

        if self.all_stocks.get(ticker) != stock_data:
            raise StockDataInsertionException(f"Failed to insert stock data for ticker {ticker}")

    def register_client(self) -> str:
        client_id = str(uuid.uuid4())
        self.clients[client_id] = []
        return client_id

    def get_stock_data_for_client(self, client_id: str) -> Dict[str, bytes]:
        if client_id not in self.clients:
            raise ValueError("Client not found")

        return {ticker: self.stock_data[ticker] for ticker in self.clients[client_id] if ticker in self.stock_data}

    def add_ticker_to_client(self, client_id: str, ticker: str):
        if client_id not in self.clients:
            raise ValueError("Client not found")

        if ticker not in self.clients[client_id]:
            self.clients[client_id].append(ticker)

