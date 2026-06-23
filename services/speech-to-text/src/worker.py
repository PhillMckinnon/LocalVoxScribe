import os
import json
from shared.rabbitmq_utils import get_connection, publish_message
from processor import process_transcription


def on_message(ch, method, properties, body):
    print(" [STT] Received audio for transcription...")

    data = json.loads(body)

    processed_data = process_transcription(data)

    summarization_payload = {
        "user_id": str(processed_data.get("user_id")),
        "chat_id": str(processed_data.get("chat_id")),
        "transcript": processed_data.get("transcript"),
        "custom_prompt": processed_data.get("custom_prompt") or "Summarize the following transcript:"
    }

    print(f" [STT] Sending transcription to summarizer for chat: {summarization_payload['chat_id']}")
    publish_message("summarization_tasks", summarization_payload)

    ch.basic_ack(delivery_tag=method.delivery_tag)



conn = get_connection()
ch = conn.channel()
ch.queue_declare(queue="transcription_tasks", durable=True)
ch.basic_qos(prefetch_count=1)

ch.basic_consume(queue="transcription_tasks", on_message_callback=on_message)
print(' [*] STT Worker waiting for messages...')
ch.start_consuming()