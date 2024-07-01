import docker
import json
import os


def read_start_config(config_path):
    with open(config_path, 'r') as file:
        return json.load(file)


def create_client_container(client_id, client_type, docker_client):
    image_name = 'flclient_image' if client_type == 'FLClient' else 'centralizedmlclient_image'
    container_name = f'{client_type.lower()}_{client_id}'

    docker_client.containers.run(
        image=image_name,
        name=container_name,
        detach=True,
        volumes={
            os.getcwd(): {'bind': '/app', 'mode': 'rw'}
        },
        environment={
            'CLIENT_ID': client_id,
            'CLIENT_TYPE': client_type
        }
    )
    print(f'{client_type} container {container_name} created and started.')


def main():
    # Initialize Docker client
    docker_client = docker.from_env()

    # Read start configuration
    config_path = './src/environment_configuration/startConfiguration.json'
    start_config = read_start_config(config_path)

    client_amount = start_config['clientAmount']

    for i in range(client_amount):
        create_client_container(i, 'FLClient', docker_client)
        create_client_container(i, 'CentralizedMLClient', docker_client)


if __name__ == '__main__':
    main()
