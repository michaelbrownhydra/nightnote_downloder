"""🛠️ Worker و Celery

تو حالت VAULT_ONLY (سرور پشتیبانِ فقط-صف، مثلاً Hostless با ۲۵۶ مگ RAM) Celery و
worker.tasks لود نمی‌شن (~۳۵ مگ صرفه‌جویی)؛ اگه کسی لازمشون داشت با __getattr__ تنبل لود می‌شن.
"""
import os

__all__ = [
    'celery_app',
    'download_file', 'send_to_telegram', 'cleanup_temp_files'
]


def _vault_only() -> bool:
    return os.environ.get("VAULT_ONLY", "").strip().lower() in ("1", "true", "yes", "on")


if not _vault_only():
    from worker.celery_app import celery_app  # noqa: F401  (Celery با import همین پکیج تسک‌ها رو رجیستر می‌کنه)
    from worker.tasks import (  # noqa: F401
        download_file, send_to_telegram, cleanup_temp_files
    )
else:
    def __getattr__(name):
        if name == "celery_app":
            from worker.celery_app import celery_app
            return celery_app
        if name in ("download_file", "send_to_telegram", "cleanup_temp_files"):
            from worker import tasks
            return getattr(tasks, name)
        raise AttributeError(name)
