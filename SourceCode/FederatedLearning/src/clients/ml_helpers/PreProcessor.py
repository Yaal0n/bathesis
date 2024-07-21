from abc import ABC, abstractmethod

from sklearn.preprocessing import MinMaxScaler


class PreProcessor(ABC):
    def __init__(self):
        pass

    @abstractmethod
    def preprocess_training_data(self, training_data):
        self.scaler = MinMaxScaler(feature_range=(0, 1))