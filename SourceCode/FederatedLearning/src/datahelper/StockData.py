from pydantic import BaseModel
from typing import Dict, List


class StockData(BaseModel):
    """
    Model representing stock data, ensures validation of incoming request bodies.

    Attributes:
        date (str): The date of the stock data.
        closing_price (float): The closing price of the stock on the given date.
        opening_price (float): The opening price of the stock on the given date.
    """
    date: str
    closing_price: float
    opening_price: float


class RegisterClientResponse(BaseModel):
    clientID: str


class GetStockDataResponse(BaseModel):
    stock_data: Dict[str, dict]
