"""
فقط صف NightNote Vault، بدون polling بات (برای سرور دوم/پشتیبان).

دو سرور با یک BOT_TOKEN نمی‌تونن هر دو getUpdates کنن (409 Conflict)، ولی ارسال
(sendAudio) با یک توکن از چند جا مشکلی نداره. این پروسه فقط از لیست Redis
«vault:jobs» برمی‌داره، آهنگ رو با yt-dlp می‌گیره و تو کانال انبار می‌ذاره؛ پس اگه
سرور اصلی خاموش باشه این یکی کار Dash AI رو انجام می‌ده و وقتی هر دو روشن‌ان بار
بینشون پخش می‌شه (BRPOP هر job رو فقط به یکی می‌ده).

اجرا: VAULT_ONLY=1 python run_all.py  (یا مستقیم: python vault_worker.py)
"""
import asyncio

from aiogram import Bot
from loguru import logger

from bot.config import settings
from utils.logger import setup_logger


async def main() -> None:
    setup_logger()
    from worker import vault_jobs

    bot = Bot(token=settings.BOT_TOKEN)
    try:
        task = vault_jobs.start(bot)
        if task is None:
            logger.error("[vault-only] صف فعال نشد (VAULT_REDIS_URL/REDIS_URL ابری لازمه)")
            return
        logger.info("[vault-only] سرور پشتیبان: فقط صف انبار، بدون polling")
        await task
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
