import logging
import os
from ruamel.yaml import YAML
from src.environment_configuration.ClientConfigurationParser import ClientConfigurationParser
import src.logging_config

src.logging_config.setup_logging()
logger = logging.getLogger('DockerComposeGenerator')


class DockerComposeGenerator:
    def __init__(self, target_directory):
        self.target_directory = target_directory
        self.fl_client_amount, self.centralized_ml_amount = self.get_client_count()
        logger.debug("FL Clients: %s, Centralized ML Clients: %s", self.fl_client_amount, self.centralized_ml_amount)

    def get_client_count(self):
        client_config_parser = ClientConfigurationParser()
        return client_config_parser.get_client_configuration()

    def load_existing_docker_compose(self):
        docker_compose_path = os.path.join(self.target_directory, 'base_docker_compose.yml')

        if os.path.exists(docker_compose_path):
            yaml = YAML()
            with open(docker_compose_path, 'r') as file:
                return yaml.load(file)

        return {'version': '3.8', 'services': {}}

    def save_docker_compose(self, docker_compose):
        output_file_path = os.path.join(self.target_directory, 'docker-compose.yml')
        logger.debug("Writing docker-compose.yml to %s", output_file_path)

        try:
            yaml = YAML()
            yaml.default_flow_style = False
            with open(output_file_path, 'w') as file:
                yaml.dump(docker_compose, file)
        except Exception as e:
            logger.error("Failed to write docker-compose.yml file: %s", e)
            raise e

    def generate_docker_compose(self):
        docker_compose = self.load_existing_docker_compose()

        for i in range(self.fl_client_amount):
            service_name = f'flclient_{i + 1}'
            docker_compose['services'][service_name] = {
                'build': {
                    'context': '.',
                    'dockerfile': 'docker/Dockerfile.FLClient'
                },
                'image': 'flclient_image:latest',
                'depends_on': {
                    'datadistributionserver': {
                        'condition': 'service_healthy'
                    }
                }
            }

        for i in range(self.centralized_ml_amount):
            service_name = f'centralized_ml_client_{i + 1}'
            docker_compose['services'][service_name] = {
                'build': {
                    'context': '.',
                    'dockerfile': 'docker/Dockerfile.CentralizedMLClient'
                },
                'image': 'centralizedmlclient_image:latest',
                'depends_on': {
                    'datadistributionserver': {
                        'condition': 'service_healthy'
                    }
                }
            }

        self.save_docker_compose(docker_compose)


if __name__ == "__main__":
    target_directory = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    generator = DockerComposeGenerator(target_directory)
    generator.generate_docker_compose()
