from abc import ABC, abstractmethod

from src.communication_helper.EClientType import EClientType


class TrainingClient(ABC):
    def __init__(self, client_type: EClientType):
        self.client_id = None
        self.client_type = client_type

    @abstractmethod
    def train_model(self):
        pass

    @abstractmethod
    def preprocess_training_data(self):
        pass

    def set_client_id(self, client_id):
        self.client_id = client_id

