import os
import asyncio
from pathlib import Path

from dotenv import load_dotenv

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart

from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo
)


BASE = Path(__file__).resolve().parent

load_dotenv(BASE / ".env")
load_dotenv(BASE.parent / "backend" / ".env")

TOKEN = os.getenv("BOT_TOKEN", "")

WEBAPP_URL = os.getenv(
    "WEBAPP_URL",
    "https://your-frontend-domain.netlify.app"
)


if not TOKEN:
    raise RuntimeError(
        "BOT_TOKEN .env fayliga kiritilmagan"
    )


bot = Bot(TOKEN)
dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message):

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📅 NewBron ilovasini ochish",
                    web_app=WebAppInfo(
                        url=WEBAPP_URL
                    )
                )
            ]
        ]
    )

    await message.answer(
        "Assalomu alaykum! 👋\n"
        "NewBron — bo'sh vaqtlarni band qilish platformasi.\n"
        "Salon, klinika yoki avtoservisdagi qulay vaqtni tanlang.",
        reply_markup=keyboard
    )


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())