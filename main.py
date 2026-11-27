import asyncio
import json
import os
import tomllib
from pathlib import Path

import aiohttp
from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramForbiddenError
from aiogram.filters import Command
from aiogram.types import LinkPreviewOptions, Message
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).parent
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
URL = "https://raw.githubusercontent.com/oversonv/nixgram/main/pyproject.toml"
REPO = "https://github.com/oversonv/nixgram/tree/main"
INTERVAL = 3600
DB = ROOT / "subscribers.json"
NO_PREVIEW = LinkPreviewOptions(is_disabled=True)

bot = Bot(os.environ["BOT_TOKEN"])
dp = Dispatcher()


def load():
    return set(json.loads(DB.read_text())) if DB.exists() else set()


def save(users):
    DB.write_text(json.dumps(sorted(users)))


def parse(version):
    return tuple(map(int, version.split(".")))


def build_message(version, info):
    return (
        f'❄️ <b>Update found! <a href="{REPO}">install</a></b>\n'
        f"Status: {info.get('status', 'unknown')}\n"
        f"Version: {version}\n"
        f"Data: {info.get('date', 'unknown')}"
    )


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
            await bot.send_message(
                chat_id, text, parse_mode="HTML", link_preview_options=NO_PREVIEW
            )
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
                    remote = tomllib.loads(await response.text())
                version = remote["project"]["version"]
                if version != notified and parse(version) > parse(VERSION):
                    info = remote.get("tool", {}).get("nixgram", {})
                    await broadcast(build_message(version, info))
                    notified = version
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
