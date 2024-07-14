from abc import ABC, abstractmethod

from cryptography.fernet import Fernet

from src.communication_helper.EClientType import EClientType


class TrainingClient(ABC):
    def __init__(self, client_type: EClientType):
        self.client_id = None
        self.client_type = client_type
        self.encryption_key = Fernet.generate_key().decode('utf-8')

    @abstractmethod
    def _initialize_local_database(self):
        pass

    @abstractmethod
    def _preprocess_training_data(self):
        pass

    @abstractmethod
    def _train_model(self):
        pass

    @abstractmethod
    def _send_training_data(self):
        pass

    def set_client_id(self, client_id):
        self.client_id = client_id

    @abstractmethod
    def process_training_data(self):
        pass

