from src.clients.TrainingClient import TrainingClient
from src.communication_helper.EClientType import EClientType


class CentralizedMLClient(TrainingClient):
    def __init__(self):
        super().__init__(EClientType.CENTRALIZED_ML)

    def _initialize_local_database(self):
        pass

    def _preprocess_training_data(self):
        pass

    def _train_model(self):
        pass

    def _send_training_data(self):
        pass

    def process_training_data(self):
        pass
