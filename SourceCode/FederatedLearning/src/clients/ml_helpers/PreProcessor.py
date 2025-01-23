from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Tuple

import pandas as pd
from sklearn.preprocessing import MinMaxScaler

import logging
import src.logging_config

from src.communication_helper.CommunicationDataModels import StockData

src.logging_config.setup_logging()
logger = logging.getLogger('PreProcessor')


class PreProcessor(ABC):
    def __init__(self):
        self.input_scaler = MinMaxScaler(feature_range=(0, 1))
        self.target_scaler = MinMaxScaler(feature_range=(0, 1))

    @abstractmethod
    def preprocess_received_data(self, total_data, fit_scaler):
        pass

    @abstractmethod
    def _normalize_data(self, data_to_normalize, fit_scaler):
        pass

    def _log_features_array(self, ticker, input_features, target_features):
        logger.debug(f"Ticker: {ticker}")
        logger.debug(f"Shape of input_features: {input_features.shape}")
        logger.debug(f"Shape of target_features: {target_features.shape}")
        logger.debug("First 5 rows of input_features:")
        logger.debug(pd.DataFrame(input_features).head(5).to_string())
        logger.debug("First 5 rows of target_features:")
        logger.debug(pd.DataFrame(target_features, columns=['closing_price', 'opening_price']).head(5).to_string())
