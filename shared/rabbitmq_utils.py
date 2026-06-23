import pika
import json
import os
import time

def get_connection():
    host = os.getenv("RABBITMQ_HOST", "localhost")
    max_retries = 20
    retry_delay = 5

    for i in range(max_retries):
        try:
            print(f"Connecting to RabbitMQ at {host} (Attempt {i + 1}/{max_retries})...")
            return pika.BlockingConnection(pika.ConnectionParameters(host=host, heartbeat=1600, blocked_connection_timeout=600))
        except pika.exceptions.AMQPConnectionError:
            print(f"RabbitMQ not ready. Retrying in {retry_delay}s...")
            time.sleep(retry_delay)

    raise Exception("Could not connect to RabbitMQ after multiple attempts.")

def publish_message(queue_name, data):
    connection = get_connection()
    channel = connection.channel()
    channel.queue_declare(queue=queue_name, durable=True)
    channel.basic_publish(
        exchange='',
        routing_key=queue_name,
        body=json.dumps(data),
        properties=pika.BasicProperties(delivery_mode=2)
    )
    connection.close()