
import asyncio
import os
import re
import tempfile
import glob

import yt_dlp
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    Message, InlineKeyboardMarkup, InlineKeyboardButton,
    CallbackQuery, FSInputFile
)

TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = -1002656301371
CHANNEL_LINK = "https://t.me/+9kKDTqVM5d41NzQy"

bot = Bot(token=TOKEN)
dp = Dispatcher()


def keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="Подписаться на канал",
            url=CHANNEL_LINK
        )],
        [InlineKeyboardButton(
            text="Я подписался — проверить",
            callback_data="check_sub"
        )]
    ])


async def is_subscribed(user_id):
    try:
        member = await bot.get_chat_member(
            CHANNEL_ID, user_id
        )
        return member.status in ("member", "administrator", "creator")
    except Exception:
        return False


@dp.message(CommandStart())
async def start(message: Message):
    if await is_subscribed(message.from_user.id):
        await message.answer(
            "Добро пожаловать в NEURA DOWNLOAD!\n\n"
            "Отправь ссылку на общедоступное видео, "
            "которое ты вправе скачивать."
        )
    else:
        await message.answer(
            "Чтобы пользоваться NEURA DOWNLOAD, "
            "подпишись на наш канал:",
            reply_markup=keyboard()
        )


@dp.callback_query(F.data == "check_sub")
async def check_sub(callback: CallbackQuery):
    if await is_subscribed(callback.from_user.id):
        await callback.message.edit_text(
            "Подписка подтверждена!\n\n"
            "Теперь отправь ссылку на видео."
        )
    else:
        await callback.answer(
            "Подписка пока не найдена. Подпишись и повтори.",
            show_alert=True
        )


def download_video(url, folder):
    options = {
        "format": "best[ext=mp4]/best",
        "outtmpl": folder + "/%(id)s.%(ext)s",
        "noplaylist": True,
        "max_filesize": 49 * 1024 * 1024,
        "quiet": True,
        "no_warnings": True
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])

    files = glob.glob(folder + "/*")
    files = [f for f in files if os.path.isfile(f)]

    if not files:
        raise Exception("Видео не найдено")

    return max(files, key=os.path.getsize)


@dp.message(F.text)
async def handle_link(message: Message):
    if not await is_subscribed(message.from_user.id):
        await message.answer(
            "Сначала подпишись на канал:",
            reply_markup=keyboard()
        )
        return

    match = re.search(r"https?://\S+", message.text)

    if not match:
        await message.answer(
            "Отправь ссылку на общедоступное видео."
        )
        return

    url = match.group(0).rstrip(".,)")

    status = await message.answer("Скачиваю видео...")

    try:
        with tempfile.TemporaryDirectory() as folder:
            path = await asyncio.to_thread(
                download_video, url, folder
            )

            await status.delete()
            await message.answer_video(
                FSInputFile(path),
                caption="NEURA DOWNLOAD"
            )

    except Exception:
        await status.edit_text(
            "Не удалось скачать видео. "
            "Проверь ссылку или попробуй другое видео."
        )


async def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
