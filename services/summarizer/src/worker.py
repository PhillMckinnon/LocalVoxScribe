import json
from shared.rabbitmq_utils import get_connection, publish_message
from processor import process_summary


def on_message(ch, method, properties, body):
    print(" [Summarizer] Received transcription for summary")
    try:
        data = json.loads(body)
        print(f"DEBUG: Summarizer received: {data}")

        summary_result = process_summary(data)

        if isinstance(summary_result, dict):
            summary_result = summary_result.get("transcript") or summary_result.get("summary") or summary_result.get(
                "result") or str(summary_result)
        elif not isinstance(summary_result, str):
            summary_result = str(summary_result)

        result_payload = {
            "user_id": data.get("user_id"),
            "chat_id": data.get("chat_id"),
            "result": summary_result
        }

        if data.get("chat_id") == "desktop_session":
            publish_message("ui_results", result_payload)
            publish_message("summary_results", result_payload)

        else:
            publish_message("bot_results", result_payload)
            publish_message("summary_results", result_payload)



        print(f"Summary ready for user {data.get('user_id', 'unknown')}")


        ch.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print(f"ERROR in summarizer: {e}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    except Exception as e:
        print(f"Error processing summary: {e}")
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)



conn = get_connection()
ch = conn.channel()

ch.queue_declare(queue="summarization_tasks", durable=True)

ch.queue_declare(queue="ui_results", durable=True)
ch.queue_declare(queue="bot_results", durable=True)
ch.queue_declare(queue="summary_results", durable=True)

ch.basic_qos(prefetch_count=1)
ch.basic_consume(queue="summarization_tasks", on_message_callback=on_message)

print(f" [*] Summarizer Worker started. Waiting for text...")
ch.start_consuming()