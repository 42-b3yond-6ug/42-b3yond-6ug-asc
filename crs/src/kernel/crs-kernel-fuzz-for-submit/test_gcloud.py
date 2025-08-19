import paramiko
from google.cloud import compute_v1

def create_instance(project_id, zone, instance_name):
    instance_client = compute_v1.InstancesClient()
    disk = compute_v1.AttachedDisk()
    disk.initialize_params = compute_v1.AttachedDiskInitializeParams(
        disk_size_gb=10,
        source_image="projects/debian-cloud/global/images/family/debian-10"
    )
    disk.boot = True
    disk.auto_delete = True
    disk.type_ = compute_v1.AttachedDisk.Type.PERSISTENT

    network_interface = compute_v1.NetworkInterface()
    network_interface.name = "global/networks/default"

    machine_type = f"zones/{zone}/machineTypes/e2-medium"

    instance = compute_v1.Instance(
        name=instance_name,
        disks=[disk],
        machine_type=machine_type,
        network_interfaces=[network_interface],
    )

    operation = instance_client.insert(
        project=project_id,
        zone=zone,
        instance_resource=instance
    )

    print(f"Creating instance {instance_name}...")
    operation.result()

def transfer_file_to_vm(ip_address, username, key_file, local_path, remote_path):
    key = paramiko.RSAKey.from_private_key_file(key_file)
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(hostname=ip_address, username=username, pkey=key)

    ftp_client = ssh.open_sftp()
    ftp_client.put(local_path, remote_path)
    ftp_client.close()
    ssh.close()
    
def run_docker_command(ip_address, username, key_file, command):
    key = paramiko.RSAKey.from_private_key_file(key_file)
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(hostname=ip_address, username=username, pkey=key)

    stdin, stdout, stderr = ssh.exec_command(command)
    print(stdout.read().decode())
    print(stderr.read().decode())

    ssh.close()