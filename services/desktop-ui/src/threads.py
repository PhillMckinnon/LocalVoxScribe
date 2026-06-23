import threading
import pika
import json
import os
from shared.rabbitmq_utils import get_connection


class ResultListener(threading.Thread):
    def __init__(self, callback):
        super().__init__(daemon=True)
        self.callback = callback

    def run(self):
        conn = get_connection()
        ch = conn.channel()
        ch.queue_declare(queue="ui_results", durable=True)


        def internal_callback(ch, method, properties, body):
            data = json.loads(body)
            result_text = data.get("result", "No result field found")
            self.callback(result_text)
            ch.basic_ack(delivery_tag=method.delivery_tag)

        ch.basic_consume(queue="ui_results", on_message_callback=internal_callback)
        ch.start_consuming()