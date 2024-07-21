import logging
import time
from typing import Dict, List

import docker

import requests
from docker.errors import ContainerError, ImageNotFound, APIError

import src.logging_config
from src.clients.CentralizedMLClient import CentralizedMLClient
from src.clients.FLClient import FLClient
from src.clients.TrainingClient import TrainingClient
from src.communication_helper.CommunicationDataModels import RegisterClientRequest, StockData, TickerData
from src.communication_helper.DataEncryptor import Encryptor
from src.communication_helper.EClientType import EClientType
from src.environment_configuration.ClientConfigurationParser import ClientConfigurationParser
from src.exceptions.ClientRegistrationException import ClientRegistrationException

src.logging_config.setup_logging()
logger = logging.getLogger('ClientCoordinator')


def create_client_container(client: TrainingClient):
    image_name = 'flclient_image:latest' if client.client_type == EClientType.FEDERATED_LEARNING else 'centralizedmlclient_image:latest'
    container_name = f'{client.client_type.lower()}_{client.client_id}'

    docker_client = docker.from_env()

    try:
        docker_client.containers.run(
            image=image_name,
            name=container_name,
            detach=True,
            environment={
                'CLIENT_ID': client.client_id,
                'CLIENT_TYPE': client.client_type
            }
        )
    except ContainerError as e:
        logger.error("Container [%s] for client [%s, %s] failed to create!", image_name, client.client_id, client.client_type)
        raise e
    except ImageNotFound as e:
        logger.error("Image %s not found to create client container!", image_name)
        raise e

    logger.info("Client [%s,%s] container with container name %s created and started", client.client_type,
                client.client_id,
                container_name)


# def _register_client_at_server(client_to_register: TrainingClient, hostname: str, port: int) -> str:
#     try:
#         payload = RegisterClientRequest(client_type=client_to_register.client_type,
#                                         client_encryption_key=client_to_register.encryption_key).dict()
#
#         logger.debug("EClientType of client_to_register: %s", client_to_register.client_type)
#
#         registration_response = requests.post(
#             f"{hostname}{port}/registerClient",
#             json=payload
#         )
#
#         registration_response.raise_for_status()
#
#         if registration_response.status_code == 200:
#             data = registration_response.json()
#             client_id = data.get("clientID")
#             logger.info("Client %s with clientID %s registered successfully!", client_to_register.client_type,
#                         client_id)
#             return client_id
#         else:
#             logger.error("Failed to register client with EClientType %s. Status code: %s, Response: %s",
#                          client_to_register.client_type, registration_response.status_code, registration_response.text)
#             raise ClientRegistrationException(
#                 f"Failed to register client with EClientType {client_to_register.client_type}. Response: {registration_response.text}")
#     except requests.exceptions.HTTPError as http_err:
#         logger.error("HTTP error occurred: %s", str(http_err))
#         raise ClientRegistrationException(f"HTTP error occurred: {str(http_err)}")
#     except requests.RequestException as e:
#         logger.error("Request failed: %s", str(e))
#         raise ClientRegistrationException(f"Request failed: {str(e)}")


# def _get_training_data_for_client(client: TrainingClient, hostname: str, port: int) -> Dict[
#     str, List[StockData]]:  #TODO change exceptions
#     try:
#         response = requests.get(f"{hostname}{port}/{client.client_id}/getTrainingData")
#         response.raise_for_status()
#         data = response.json()
#
#         client_encryptor = Encryptor(client.encryption_key)
#
#         # Instantiate TickerData from the response JSON
#         ticker_data = TickerData(**data)
#
#         decrypted_data = {}
#
#         for ticker, encrypted_stock_data in ticker_data.stock_data.items():
#             decrypted_data_list = []
#
#             #logger.debug("Received encrypted training data for client %s: %s", client.client_id, encrypted_stock_data)
#
#             for price_data in encrypted_stock_data:
#                 #logger.debug("Received encrypted price_data in training data: %s", price_data)
#                 decrypted_date = client_encryptor.decrypt(price_data.encrypted_date)
#                 decrypted_closing_price = client_encryptor.decrypt(price_data.encrypted_closing_price)
#                 decrypted_opening_price = client_encryptor.decrypt(price_data.encrypted_opening_price)
#
#                 try:
#                     decrypted_closing_price = float(decrypted_closing_price)
#                     decrypted_opening_price = float(decrypted_opening_price)
#                 except ValueError as e:
#                     logger.error("Failed to convert decrypted string to float: %s", str(e))
#                     raise ClientRegistrationException(f"Invalid data format: {str(e)}")
#
#                 decrypted_stock_data = StockData(
#                     date=decrypted_date,
#                     closing_price=decrypted_closing_price,
#                     opening_price=decrypted_opening_price
#                 )
#
#                 decrypted_data_list.append(decrypted_stock_data)
#
#             decrypted_data[ticker] = decrypted_data_list
#
#         return decrypted_data
#     except requests.exceptions.HTTPError as http_err:
#         logger.error("HTTP error occurred: %s", str(http_err))
#         raise ClientRegistrationException(f"HTTP error occurred: {str(http_err)}")
#     except requests.RequestException as e:
#         logger.error("Request failed: %s", str(e))
#         raise ClientRegistrationException(f"Request failed: {str(e)}")


# def _wait_for_training_data_ready(hostname: str, port: int):
#     url = f"{hostname}{port}/training-data/status"
#     while True:
#         try:
#             response = requests.get(url)
#             response.raise_for_status()
#             if response.json().get("status"):
#                 break
#         except requests.RequestException as e:
#             # Log the exception if needed
#             pass
#         time.sleep(1)


def main():
    client_config_parser = ClientConfigurationParser()
    fl_clients_amount, centralized_ml_clients_amount = client_config_parser.get_client_configuration()
    distribution_server_hostname = client_config_parser.get_distribution_server_host_name()
    distribution_server_port = client_config_parser.get_distribution_server_port()

    aggregation_server_hostname = ""
    aggregation_server_port = 0

    fl_clients: List[FLClient] = []

    for i in range(fl_clients_amount):
        fl_client = FLClient()
        client_id = _register_client_at_server(fl_client, distribution_server_hostname, distribution_server_port)
        fl_client.client_id = client_id
        create_client_container(fl_client)
        fl_clients.append(fl_client)

    # _wait_for_training_data_ready(distribution_server_hostname, distribution_server_port)
    #
    # for client in fl_clients:
    #     training_data_for_client = _get_training_data_for_client(client, distribution_server_hostname,
    #                                                              distribution_server_port)
    #
    #     if len(training_data_for_client) == 0:
    #         logger.error("Received training data for client [%s] is empty!", client.client_id)
    #     else:
    #         for ticker, stockdata in training_data_for_client.items():
    #             stockdata_amount = len(stockdata)
    #             first_date = stockdata[0].date
    #             last_date = stockdata[stockdata_amount-1].date
    #
    #             logger.debug("Received training data for client [%s; %s]: {%s}: count=%d, first_date=%s, last_date=%s",
    #                          client.client_id, client.client_type, ticker, stockdata_amount, first_date, last_date)
    #
    #     client.process_training_data(training_data_for_client)
    #
    # for i in range(centralized_ml_clients_amount):
    #     centralized_ml_client = CentralizedMLClient()
    #     client_id = _register_client_at_server(centralized_ml_client, distribution_server_hostname,
    #                                            distribution_server_port)
    #     centralized_ml_client.client_id = client_id
    #     create_client_container(centralized_ml_client)


if __name__ == '__main__':
    main()
