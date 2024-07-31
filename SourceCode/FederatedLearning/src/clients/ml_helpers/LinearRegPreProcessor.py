import pandas as pd

from src.clients.ml_helpers.PreProcessor import PreProcessor

from typing import Dict, List, Tuple
from src.clients.ml_helpers.PreProcessor import PreProcessor
from src.communication_helper.CommunicationDataModels import StockData
import numpy as np

import logging
import src.logging_config

src.logging_config.setup_logging()
logger = logging.getLogger('LinearRegPreprocessor')


class LinearRegPreProcessor(PreProcessor):
    def __init__(self):
        super().__init__()

    def preprocess_received_data(self, total_data: Dict[str, List[StockData]]) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
        lr_training_set = self._create_preprocessed_dataset(total_data)

        normalized_training_set = self._normalize_data(lr_training_set, True)

        return normalized_training_set

    def _create_preprocessed_dataset(self, data: Dict[str, List[StockData]]) -> Dict[str, Tuple[np.ndarray, np.ndarray]]:
        lr_dataset = {}

        for ticker, stock_list in data.items():
            df = pd.DataFrame([{
                'date': stock.date,
                'closing_price': stock.closing_price,
                'opening_price': stock.opening_price,
                'highest_price': stock.highest_price,
                'lowest_price': stock.lowest_price,
                'volume': stock.volume
            } for stock in stock_list])

            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values(by='date').reset_index(drop=True)

            for i in range(1, 6):
                df[f'closing_price-{i}'] = df['closing_price'].shift(i)
                df[f'opening_price-{i}'] = df['opening_price'].shift(i)
                df[f'highest_price-{i}'] = df['highest_price'].shift(i)
                df[f'lowest_price-{i}'] = df['lowest_price'].shift(i)
                df[f'volume-{i}'] = df['volume'].shift(i)

            df.dropna(inplace=True)

            input_features = df.drop(
                columns=['date', 'closing_price', 'opening_price', 'highest_price', 'lowest_price', 'volume']).values
            target_features = df[['closing_price', 'opening_price']].values

            self._log_features_array(ticker, input_features, target_features)

            lr_dataset[ticker] = (input_features, target_features)

        return lr_dataset

    def _normalize_data(self, data_to_normalize: Dict[str, Tuple[np.ndarray, np.ndarray]], fit_scaler: bool) -> Dict[
        str, Tuple[np.ndarray, np.ndarray]]:
        normalized_data = {}

        for ticker, (input_features, target_features) in data_to_normalize.items():
            if fit_scaler:
                input_features = self.input_scaler.fit_transform(input_features)
                target_features = self.input_scaler.fit_transform(target_features)
            else:
                input_features = self.input_scaler.transform(input_features)
                target_features = self.input_scaler.transform(target_features)

            self._log_features_array(ticker, input_features, target_features)

            normalized_data[ticker] = (input_features, target_features)

        return normalized_data
