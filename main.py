import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from database.models import async_main

from handlers.cmd import cmd
from handlers.callback import call
from handlers.admin import adm
from handlers.message import msg

from config import TOKEN_TG



async def main() -> None:
    bot = Bot(token=TOKEN_TG, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_routers(cmd,call,adm,msg)
    await async_main()
    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())