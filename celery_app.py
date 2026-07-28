# celery_app.py
from celery import Celery
from celery.schedules import crontab

celery = Celery('hm2_app')

celery.conf.update(
    broker_url='redis://127.0.0.1:6379/0',
    result_backend='redis://127.0.0.1:6379/0',

    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',

    # India Standard Time (IST = UTC+5:30) — schedules use local Indian clock
    timezone='Asia/Kolkata',
    enable_utc=True,

    include=['backend.tasks'],

    task_routes={
        'backend.tasks.send_deadline_reminder': {'queue': 'notifications'},
        'backend.tasks.daily_deadline_reminders': {'queue': 'notifications'},
        'backend.tasks.generate_monthly_company_report': {'queue': 'reports'},
        'backend.tasks.generate_monthly_admin_report': {'queue': 'reports'},
        'backend.tasks.export_applications_data': {'queue': 'exports'},
    },

    beat_schedule={
        'daily-deadline-reminders': {
            'task': 'backend.tasks.daily_deadline_reminders',
            'schedule': crontab(hour=8, minute=0),  # 8:00 AM IST daily
        },
        'monthly-admin-report': {
            'task': 'backend.tasks.generate_monthly_admin_report',
            'schedule': crontab(hour=9, minute=0, day_of_month=1),  # 9:00 AM IST on 1st
        },
    }
)

# If you want the variable named `app` as well (so "from celery_app import app"):
app = celery

if __name__ == '__main__':
    celery.start()
