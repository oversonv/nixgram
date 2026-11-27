import asyncio
import os
import re

import aiohttp
from aiogram import Bot
from dotenv import load_dotenv

load_dotenv()

VERSION = "1.0.0"
TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = int(os.environ["CHAT_ID"])
URL = os.environ["RAW_URL"]
INTERVAL = 3600


def parse(version):
    return tuple(map(int, version.split(".")))


async def main():
    bot = Bot(TOKEN)
    notified = None
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(URL) as response:
                    text = await response.text()
                remote = re.search(r'^VERSION = "(.+?)"', text, re.M).group(1)
                if remote != notified and parse(remote) > parse(VERSION):
                    await bot.send_message(CHAT_ID, f"New version available: {remote}")
                    notified = remote
            except Exception as error:
                print(f"Check failed: {error}")
            await asyncio.sleep(INTERVAL)


asyncio.run(main())
