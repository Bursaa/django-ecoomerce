from django.apps import AppConfig


class OlxConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "olx"

    """def ready(self):
        from apscheduler.schedulers.background import BackgroundScheduler
        from . import platform_senders
        scheduler = BackgroundScheduler()
        scheduler.add_job(platform_senders.refresh_olx_token_every_4_hours, 'interval', hours=4)
        scheduler.add_job(platform_senders.check_time_of_invalidation, 'interval', seconds=1)
        scheduler.add_job(platform_senders.refresh_advert_every_week, 'interval', days=7)
        scheduler.start()"""
