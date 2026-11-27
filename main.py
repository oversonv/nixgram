import asyncio
import json
import os
import re
from pathlib import Path

import aiohttp
from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramForbiddenError
from aiogram.filters import Command
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()

VERSION = "1.0.0"
URL = os.getenv("RAW_URL", "https://raw.githubusercontent.com/oversonv/nixgram/main/main.py")
INTERVAL = 3600
DB = Path("subscribers.json")

bot = Bot(os.environ["BOT_TOKEN"])
dp = Dispatcher()


def load():
    return set(json.loads(DB.read_text())) if DB.exists() else set()


def save(users):
    DB.write_text(json.dumps(sorted(users)))


def parse(version):
    return tuple(map(int, version.split(".")))


@dp.message(Command("start"))
async def start(message: Message):
    users = load()
    users.add(message.chat.id)
    save(users)
    await message.answer(f"Subscribed to updates. Current version: {VERSION}")


@dp.message(Command("stop"))
async def stop(message: Message):
    users = load()
    users.discard(message.chat.id)
    save(users)
    await message.answer("Unsubscribed")


async def broadcast(text):
    users = load()
    for chat_id in list(users):
        try:
            await bot.send_message(chat_id, text)
        except TelegramForbiddenError:
            users.discard(chat_id)
        except Exception as error:
            print(f"Send to {chat_id} failed: {error}")
    save(users)


async def watcher():
    notified = None
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(URL) as response:
                    text = await response.text()
                remote = re.search(r'^VERSION = "(.+?)"', text, re.M).group(1)
                if remote != notified and parse(remote) > parse(VERSION):
                    await broadcast(f"New version available: {remote} (current: {VERSION})")
                    notified = remote
            except Exception as error:
                print(f"Check failed: {error}")
            await asyncio.sleep(INTERVAL)


async def main():
    task = asyncio.create_task(watcher())
    try:
        await dp.start_polling(bot)
    finally:
        task.cancel()
        await bot.session.close()


asyncio.run(main())
