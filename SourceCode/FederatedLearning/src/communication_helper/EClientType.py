from enum import Enum

from pydantic import BaseModel


class EClientType(str, Enum):
    FEDERATED_LEARNING = 'federated_learning'
    CENTRALIZED_ML = 'centralized_ml'
