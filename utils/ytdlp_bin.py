"""
مسیر اجرای yt-dlp. رو هاست‌هایی مثل Wispbyte پکیج با pip نصب شده ولی فایل
اجرایی `yt-dlp` تو PATH نیست (stdbuf: No such file or directory)، پس اگه پیدا
نشد از `python -m yt_dlp` استفاده می‌کنیم.
"""
import shutil
import sys

YTDLP_CMD: list[str] = ["yt-dlp"] if shutil.which("yt-dlp") else [sys.executable, "-m", "yt_dlp"]
