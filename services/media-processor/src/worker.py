import json
import pika
import time
from processor import process_media
from shared.rabbitmq_utils import get_connection


def callback(ch, method, properties, body):
    try:
        data = json.loads(body)
        file_path = data.get('file_path')

        print(f" [worker] Received task: {file_path}")

        audio_path = process_media(file_path)

        if not audio_path:
            print(" [!] Processing failed, dropping message to avoid infinite loop.")
            ch.basic_ack(delivery_tag=method.delivery_tag)
            return

        data['audio_path'] = audio_path


        ch.basic_publish(
            exchange='',
            routing_key='transcription_tasks',
            body=json.dumps(data),
            properties=pika.BasicProperties(delivery_mode=2)
        )

        print(f" [-->] RELAY SUCCESS: Sent to transcription_tasks")

        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print(f" [!!!] CRITICAL WORKER ERROR: {e}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)


def start_worker():
    while True:
        try:
            print(" [*] Connecting to RabbitMQ...")
            conn = get_connection()
            ch = conn.channel()

            ch.queue_declare("media_tasks", durable=True)
            ch.queue_declare("transcription_tasks", durable=True)

            ch.basic_qos(prefetch_count=1)

            ch.basic_consume(queue="media_tasks", on_message_callback=callback)

            print(" [*] Media Processor is ONLINE. Waiting for videos...")
            ch.start_consuming()
        except pika.exceptions.AMQPConnectionError:
            print(" [!] Connection failed. RabbitMQ might be starting or under Memory Alarm. Retrying in 5s...")
            time.sleep(5)
        except Exception as e:
            print(f" [!] Unexpected error: {e}. Restarting worker...")
            time.sleep(5)


if __name__ == "__main__":
    start_worker()