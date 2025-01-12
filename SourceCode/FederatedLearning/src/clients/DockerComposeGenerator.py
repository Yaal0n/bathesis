import logging
import os
from ruamel.yaml import YAML
from src.environment_configuration.ClientConfigurationParser import ClientConfigurationParser
import src.logging_config
from src.exceptions.DockerComposeGenerationException import DockerComposeGenerationException

src.logging_config.setup_logging()
logger = logging.getLogger('DockerComposeGenerator')


class DockerComposeGenerator:
    def __init__(self, docker_compose_directory):
        self.docker_compose_directory = docker_compose_directory
        self.fl_client_amount, self.centralized_ml_amount = self.get_client_count()
        logger.debug("FL Clients: %s, Centralized ML Clients: %s", self.fl_client_amount, self.centralized_ml_amount)

    def get_client_count(self):
        client_config_parser = ClientConfigurationParser()
        return client_config_parser.get_client_configuration()

    def load_existing_docker_compose(self):
        docker_compose_path = os.path.join(self.docker_compose_directory, 'base_docker_compose.yml')

        logger.debug("Reading base_docker_compose.yml from path: %s", docker_compose_path)

        if os.path.exists(docker_compose_path):
            yaml = YAML()
            with open(docker_compose_path, 'r') as file:
                return yaml.load(file)

        logger.error("base_docker_compose.yml file to generate docker-compose file not found under path %s!",
                     docker_compose_path)
        raise FileNotFoundError(
            f"base_docker_compose.yml file to generate docker-compose file not found under path {docker_compose_path}!")

    def save_docker_compose(self, docker_compose):
        output_file_path = os.path.join(self.docker_compose_directory, 'docker-compose.yml')

        logger.debug("Writing docker-compose.yml to %s", output_file_path)

        try:
            yaml = YAML()
            yaml.default_flow_style = False
            with open(output_file_path, 'w') as file:
                yaml.dump(docker_compose, file)
        except Exception as e:
            logger.error("Failed to write docker-compose.yml file: %s", e)
            raise DockerComposeGenerationException(f"Failed to write docker-compose.yml file: {str(e)}")

    def generate_docker_compose(self):
        docker_compose = self.load_existing_docker_compose()

        # Update replicas for FLClients
        if 'flclient' in docker_compose['services']:
            docker_compose['services']['flclient']['deploy']['replicas'] = self.fl_client_amount
            logger.debug("Set FLClient replicas to %s", self.fl_client_amount)
        else:
            raise DockerComposeGenerationException(f"Invalid base_docker_compose.yml file! No flclient service found!")

        # Update replicas for Centralized ML Clients
        if 'centralized_ml_client' in docker_compose['services']:
            docker_compose['services']['centralized_ml_client']['deploy']['replicas'] = self.centralized_ml_amount
            logger.debug("Set Centralized ML Client replicas to %s", self.centralized_ml_amount)
        else:
            raise DockerComposeGenerationException(f"Invalid base_docker_compose.yml file! No centralized_ml_client service found!")

        logger.info("docker-compose.yml has been generated with updated replicas!")

        self.save_docker_compose(docker_compose)


if __name__ == "__main__":
    target_directory = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    generator = DockerComposeGenerator(target_directory)
    generator.generate_docker_compose()
