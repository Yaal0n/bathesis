from src.clients.TrainingClient import TrainingClient
from src.communication_helper.EClientType import EClientType


class FLClient(TrainingClient):

    def __init__(self):
        super().__init__(EClientType.FEDERATED_LEARNING)

    def _initialize_local_database(self):
        print("")

    def _preprocess_training_data(self):
        print("")

    def _train_model(self):
        print("")

    def _send_training_data(self):
        print("")

    def process_training_data(self, training_data):
        # self._initialize_local_database()
        # self._preprocess_training_data()
        # self._train_model()
        # self._send_training_data()
        print("")
