from enum import Enum



class EClientType(str, Enum):
    FEDERATED_LEARNING = 'federated_learning'
    CENTRALIZED_ML = 'centralized_ml'
