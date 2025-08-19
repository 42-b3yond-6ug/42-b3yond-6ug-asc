import pika
import os
import json

user_name = 'aixcc'
password = 'password'
if 'RABBITMQ_USER' in os.environ:
    user_name = os.environ['RABBITMQ_USER']
if 'RABBITMQ_PASSWORD' in os.environ:
    password = os.environ['RABBITMQ_PASSWORD']
host = 'localhost'
port = 5672
if 'RABBITMQ_HOST' in os.environ:
    host = os.environ['RABBITMQ_HOST']
if 'RABBITMQ_PORT' in os.environ:
    port = os.environ['RABBITMQ_PORT']
    
credentials = pika.PlainCredentials(user_name, password)
connection = pika.BlockingConnection(pika.ConnectionParameters(host, port, '/', credentials))
channel = connection.channel()

channel.queue_declare(queue='kernel_fuzzing_task', durable=True)
channel.queue_declare(queue='kernel_fuzzing_result', durable=True)

def msg_callback(ch, method, properties, body):
    print(" [x] Received %r" % body)
    # Send a reply back to the server
    ch.basic_ack(delivery_tag=method.delivery_tag)
    # ch.stop_consuming()
    
channel.basic_consume(queue='kernel_fuzzing_result', on_message_callback=msg_callback, auto_ack=False)

data1 = {'mode': 'in-process', 'parallel': 1, 'kernel': '/crs_scratch/bzImage', 'harness': '/crs_scratch/harness', 'cp_name': 'linux kernel', 'harness_name': 'test_harness', 'harness_id': 'id_1'}
data2 = {'mode': 'in-process-proto', 'parallel': 1, 'kernel': '/crs_scratch/bzImage', 'harness': '/crs_scratch/harness', 'cp_name': 'linux kernel', 'harness_name': 'test_harness', 'harness_id': 'id_1'}
data3 = {'mode': 'stateful', 'parallel': 1, 'kernel': '/crs_scratch/bzImage', 'harness': '/crs_scratch/harness', 'cp_name': 'linux kernel', 'harness_name': 'test_harness', 'harness_id': 'id_1'}

# publish msg to the client
channel.basic_publish(exchange='',
                        routing_key='kernel_fuzzing_task',
                        body=json.dumps(data1))
channel.basic_publish(exchange='',
                        routing_key='kernel_fuzzing_task',
                        body=json.dumps(data2))
channel.basic_publish(exchange='',
                        routing_key='kernel_fuzzing_task',
                        body=json.dumps(data3))

channel.start_consuming()