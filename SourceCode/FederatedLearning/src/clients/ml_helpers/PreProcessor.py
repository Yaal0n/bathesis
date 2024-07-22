from abc import ABC, abstractmethod

from sklearn.preprocessing import MinMaxScaler


class PreProcessor(ABC):
    def __init__(self):
        self.scaler = MinMaxScaler(feature_range=(0, 1))

    @abstractmethod
    def preprocess_training_data(self, training_data):
        pass