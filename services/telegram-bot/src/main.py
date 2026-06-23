# main.py
import os
import asyncio
import logging
import json
import aio_pika
import re
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer

from handlers import router as bot_router
from shared.db_manager import init_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("TELEGRAM_TOKEN")
CUSTOM_API_URL = os.getenv("TELEGRAM_API_URL", "https://api.telegram.org")


async def result_consumer(bot: Bot):
    host = os.getenv("RABBIT_HOST", "rabbitmq")

    while True:
        try:
            connection = await aio_pika.connect_robust(f"amqp://guest:guest@{host}/")
            async with connection:
                channel = await connection.channel()
                queue = await channel.declare_queue("bot_results", durable=True)

                logger.info("MQ consumer ready (async)")

                async for message in queue:
                    async with message.process():
                        try:
                            data = json.loads(message.body)
                            chat_id = data.get("chat_id")
                            result_text = data.get("result", "")

                            if chat_id and result_text:
                                await bot.send_message(chat_id, result_text)
                        except Exception as e:
                            logger.error(f"Error: {e}")

        except Exception as e:
            logger.error(f"Connection error: {e}")
            await asyncio.sleep(5)


async def main():
    init_db()
    session = AiohttpSession(api=TelegramAPIServer.from_base(CUSTOM_API_URL))
    bot = Bot(token=TOKEN, session=session)
    dp = Dispatcher()
    dp.include_router(bot_router)

    asyncio.create_task(result_consumer(bot))

    logger.info("Bot started and polling...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    if not TOKEN:
        logger.error("No TELEGRAM_TOKEN found!")
    else:
        asyncio.run(main())