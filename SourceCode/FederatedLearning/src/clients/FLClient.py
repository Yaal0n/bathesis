from src.clients.TrainingClient import TrainingClient
from src.communication_helper.EClientType import EClientType


class FLClient(TrainingClient):

    def __init__(self):
        super().__init__(EClientType.FEDERATED_LEARNING)

    def preprocess_training_data(self):
        pass
    def train_model(self):
        pass


