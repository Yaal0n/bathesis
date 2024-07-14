from pydantic import BaseModel
from typing import Dict, List

from src.communication_helper import EClientType


class StockData(BaseModel):
    """
    Model representing stock data, ensures validation of incoming request containing StockData.

    Attributes:
        date (str): The date of the stock data.
        closing_price (float): The closing price of the stock on the given date.
        opening_price (float): The opening price of the stock on the given date.
    """
    date: str
    closing_price: float
    opening_price: float


class EncryptedStockData(BaseModel):
    """
    Model representing encrypted stock data, ensures validation of incoming request containing encrypted StockData.

    Attributes:
        encrypted_date (str): The encrypted date of the stock data.
        encrypted_closing_price (str): The encrypted closing price of the stock on the given date.
        encrypted_opening_price (str): The encrypted opening price of the stock on the given date.
    """
    encrypted_date: str
    encrypted_closing_price: str
    encrypted_opening_price: str


class RegisterClientRequest(BaseModel):
    client_type: EClientType
    client_encryption_key: str

    class Config:
        arbitrary_types_allowed = True


class TickerData(BaseModel):
    stock_data: Dict[str, List[EncryptedStockData]]
