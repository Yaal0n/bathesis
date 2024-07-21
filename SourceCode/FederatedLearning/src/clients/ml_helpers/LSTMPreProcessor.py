from typing import Dict, List
from src.clients.ml_helpers.PreProcessor import PreProcessor
from src.communication_helper.CommunicationDataModels import StockData
import numpy as np
from sklearn.preprocessing import MinMaxScaler


class LSTMPreProcessor(PreProcessor):
    def __init__(self):
        self.scaler = MinMaxScaler()

    def preprocess_training_data(self, training_data: Dict[str, List[StockData]]):
        time_steps = 5
        normalized_total_data = self._normalize_training_data(training_data)
        training_data, testing_data = self._split_training_data(normalized_total_data)
        lstm_training_set = {}
        lstm_testing_set = {}

        for ticker, stock_list in training_data.items():
            X_train, y_train = self._create_lstm_dataset(stock_list, time_steps)
            X_train = self._reshape_input(X_train)
            lstm_training_set[ticker] = (X_train, y_train)

        for ticker, stock_list in testing_data.items():
            X_test, y_test = self._create_lstm_dataset(stock_list, time_steps)
            X_test = self._reshape_input(X_test)
            lstm_testing_set[ticker] = (X_test, y_test)

        return lstm_training_set, lstm_testing_set

    def _normalize_training_data(self, total_data: Dict[str, List[StockData]]) -> Dict[str, List[StockData]]:
        for ticker, stock_list in total_data.items():
            # Extract data to normalize
            closing_prices = [stock.closing_price for stock in stock_list]
            opening_prices = [stock.opening_price for stock in stock_list]
            highest_prices = [stock.highest_price for stock in stock_list]
            lowest_prices = [stock.lowest_price for stock in stock_list]
            volumes = [stock.volume for stock in stock_list]

            # Combine data into a 2D array for scaling
            data = list(zip(closing_prices, opening_prices, highest_prices, lowest_prices, volumes))

            # Fit and transform the data
            normalized_data = self.scaler.fit_transform(data)

            # Update the StockData objects with normalized values
            for i, stock in enumerate(stock_list):
                stock.closing_price, stock.opening_price, stock.highest_price, stock.lowest_price, stock.volume = \
                    normalized_data[i]

        return total_data

    def _split_training_data(self, total_data: Dict[str, List[StockData]]):
        training_data = {}
        testing_data = {}

        for ticker, stock_list in total_data.items():
            # Sort the stock data by date
            sorted_stock_list = sorted(stock_list, key=lambda x: x.date)

            # Determine the split index for 65:35 ratio
            split_index = int(len(sorted_stock_list) * 0.65)

            # Split the data into training and testing sets
            train_data = sorted_stock_list[:split_index]
            test_data = sorted_stock_list[split_index:]

            # Store the split data in their respective dictionaries
            training_data[ticker] = train_data
            testing_data[ticker] = test_data

        return training_data, testing_data

    def _create_lstm_dataset(self, stock_data: List[StockData], time_steps: int = 5):
        X, y = [], []

        for i in range(len(stock_data) - time_steps):
            X.append([
                [stock_data[j].closing_price, stock_data[j].opening_price, stock_data[j].highest_price,
                 stock_data[j].lowest_price, stock_data[j].volume]
                for j in range(i, i + time_steps)
            ])
            y.append([
                stock_data[i + time_steps].closing_price,
                stock_data[i + time_steps].opening_price
            ])

        return np.array(X), np.array(y)

    def _reshape_input(self, X: np.ndarray) -> np.ndarray:
        # Reshape input to be [samples, time steps, features]
        return X.reshape((X.shape[0], X.shape[1], X.shape[2]))
