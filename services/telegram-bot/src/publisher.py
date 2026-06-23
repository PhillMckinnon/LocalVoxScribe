import pika
import json
import os


def publish_task(queue_name, data):
    host = os.getenv("RABBIT_HOST", "localhost")
    connection = pika.BlockingConnection(pika.ConnectionParameters(host=host))
    channel = connection.channel()
    channel.queue_declare(queue=queue_name, durable=True)

    channel.basic_publish(
        exchange='',
        routing_key=queue_name,
        body=json.dumps(data),
        properties=pika.BasicProperties(delivery_mode=2)  # Persistent
    )
    connection.close()