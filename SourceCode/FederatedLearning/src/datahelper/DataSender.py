from typing import List

import requests

from src.datahelper.DataEncryptor import EncryptorA
from src.datahelper.StockData import StockData


class DataSender:
    def __init__(self, hostname: str, port: int, encryption_key: str):
        self.hostname = hostname
        self.port = port
        self.encryptor = Encryptor(encryption_key)

    def send_to_distribution_server(self, total_stock_data: dict[str, List[StockData]]):
        for ticker in total_stock_data:
            encrypted_stock_data = []

            for price_data in total_stock_data[ticker]:
                price_data_json = price_data.json()
                encrypted_price_data = self.encryptor.encrypt(price_data_json.encode())
                encrypted_stock_data.append(encrypted_price_data.decode())

            response = requests.post(
                f"{self.hostname}{self.port}/{ticker}/insertData",
                json=encrypted_stock_data
            )

            if response.status_code == 201:
                print(f"Response from server: {response.json()}")
            else:
                print(f"Failed to insert data. Status code: {response.status_code}, Response: {response.text}")

