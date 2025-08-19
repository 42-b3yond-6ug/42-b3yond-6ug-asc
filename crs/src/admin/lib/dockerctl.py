import docker
from docker.models.containers import Container
import os
from config import AIXCC_CRS_SCRATCH_SPACE, DOCKER_HOST


class DockerControl:
    def __init__(self):
        self.client = docker.from_env()

    def start_container(self, image, name=None, volumes=None, ports=None, environment=None):
        """
        Start a new Docker container.

        :param image: str - The image to use for creating the container.
        :param name: str - Optional name for the container.
        :param volumes: dict - Optional volumes to mount {host_path: {'bind': container_path, 'mode': 'rw'}}
        :param ports: dict - Optional port mappings {container_port: host_port}
        :param environment: dict - Optional environment variables {var_name: value}
        """
        container = self.client.containers.run(
            image,
            command=['sh', '-c', 'while true; do sleep 10; done'],
            name=name,
            volumes=volumes,
            ports=ports,
            environment=environment,
            remove=True,
            detach=True
        )
        return container

    def get_container(self, container_id):
        """
        Get an existing container by ID or name.

        :param container_id: str - The ID or name of the container to retrieve.
        """
        return self.client.containers.get(container_id)

    def exec_command(self, container_id, command):
        """
        Execute a command in a running container.

        :param container_id: str - The ID of the container.
        :param command: str - The command to execute inside the container.
        """
        container = self.get_container(container_id)
        exit_code, output = container.exec_run(command)
        return output.decode()

    def stop_container(self, container_id):
        """
        Stop a running container.

        :param container_id: str - The ID or name of the container to stop.
        """
        container = self.get_container(container_id)
        container.stop()

# Example usage:


def test_one(image_name="ubuntu:latest"):
    docker_control = DockerControl()
    container = docker_control.start_container(
        image_name,
        volumes={AIXCC_CRS_SCRATCH_SPACE: {
            'bind': AIXCC_CRS_SCRATCH_SPACE, 'mode': 'rw'}},
        ports={'8888/tcp': 8888},
        environment={'DOCKER_HOST': DOCKER_HOST}
    )

    print(f"Container {container.id} started")

    # Optionally stop the container
    docker_control.stop_container(container.id)
    print(f"Container {container.id} stopped")
